"use client";

import React, { useEffect, useMemo, useState } from "react";
import {
  Ambulance,
  CalendarClock,
  Car,
  CarFront,
  Check,
  MapPin,
  ShieldCheck,
  Users,
} from "lucide-react";
import type { Locale } from "../../i18n/config";
import { formatDhakaDateTime, formatDisplayNumber, t } from "../../i18n/format";
import { ApiError } from "../../api/client";
import {
  useAreaList,
  useCreateRide,
  useFacilityDirectory,
  useProfile,
  useRideEstimate,
} from "../../api/queries/hooks";
import type { Appointment, RideBookingItem, RideEstimateResponse, RideVehicleType } from "../../api/queries/types";
import { cn } from "../../lib/cn";
import { Dialog, DialogContent } from "../ui/overlays";
import { Button } from "../ui/button";
import { Alert } from "../ui/states";
import { useToast } from "../Toast/Toast";

function toLocalDateTimeInput(iso: string | null | undefined): string {
  const dt = iso ? new Date(iso) : new Date(Date.now() + 45 * 60_000);
  if (Number.isNaN(dt.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(dt.getHours())}:${pad(dt.getMinutes())}`;
}

function VehicleIcon({ type, className = "size-5" }: { type: RideVehicleType; className?: string }) {
  if (type === "ambulance") return <Ambulance aria-hidden className={className} />;
  if (type === "microbus") return <Users aria-hidden className={className} />;
  if (type === "car") return <CarFront aria-hidden className={className} />;
  return <Car aria-hidden className={className} />;
}

export interface ScheduleRideModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  locale: Locale;
  appointment?: Appointment | null;
  onBooked?: (ride: RideBookingItem) => void;
}

export function ScheduleRideModal({
  open,
  onOpenChange,
  locale,
  appointment = null,
  onBooked,
}: ScheduleRideModalProps) {
  const isBn = locale === "bn";
  const L = (k: string) => t(locale, `rides.${k}`);
  const toast = useToast();

  const profile = useProfile(open);
  const facilities = useFacilityDirectory();
  const estimateMut = useRideEstimate();
  const createMut = useCreateRide();

  const [facilityId, setFacilityId] = useState<string>(appointment?.facility_id ?? "");
  const [divisionId, setDivisionId] = useState<string>("");
  const [districtId, setDistrictId] = useState<string>("");
  const [upazilaId, setUpazilaId] = useState<string>("");
  const [areaSeeded, setAreaSeeded] = useState(false);

  const [pickupAddress, setPickupAddress] = useState("");
  const [pickupPhone, setPickupPhone] = useState("");
  const [pickupTime, setPickupTime] = useState("");
  const [timeTouched, setTimeTouched] = useState(false);

  const [vehicleType, setVehicleType] = useState<RideVehicleType>("cng");
  const [vehicleTouched, setVehicleTouched] = useState(false);
  const [roundTrip, setRoundTrip] = useState(false);
  const [needsWheelchair, setNeedsWheelchair] = useState(false);
  const [needsOxygen, setNeedsOxygen] = useState(false);
  const [attendantCount, setAttendantCount] = useState(1);
  const [notes, setNotes] = useState("");
  const [estimate, setEstimate] = useState<RideEstimateResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const divisions = useAreaList("division", undefined, open);
  const districts = useAreaList("district", divisionId || undefined, open && Boolean(divisionId));
  const upazilas = useAreaList("upazila", districtId || undefined, open && Boolean(districtId));

  // Sync modal defaults when opened or appointment changes
  useEffect(() => {
    if (!open) return;
    setError(null);
    setTimeTouched(false);
    setVehicleTouched(false);
    if (appointment?.facility_id) {
      setFacilityId(appointment.facility_id);
    } else if (!facilityId && facilities.data && facilities.data.length > 0) {
      setFacilityId(facilities.data[0].id);
    }
    if (!pickupTime) {
      const baseIso = appointment?.slot?.start
        ? new Date(new Date(appointment.slot.start).getTime() - 45 * 60_000).toISOString()
        : null;
      setPickupTime(toLocalDateTimeInput(baseIso));
    }
  }, [open, appointment?.id, appointment?.facility_id, appointment?.slot?.start, facilities.data]);

  // Seed patient's saved 3-level area & contact phone once profile loads
  useEffect(() => {
    if (!open || !profile.data) return;
    const p = profile.data.patient;
    if (!pickupPhone) {
      setPickupPhone(p?.phone || profile.data.user.phone || "");
    }
    if (!areaSeeded && p?.area) {
      setDivisionId(p.area.division_id ?? "");
      setDistrictId(p.area.district_id ?? "");
      setUpazilaId(p.area.upazila_id ?? "");
      setAreaSeeded(true);
    }
  }, [open, profile.data, areaSeeded, pickupPhone]);

  const effectivePickupAreaId = upazilaId || districtId || divisionId || null;
  const effectiveFacilityId = appointment?.facility_id || facilityId || null;

  // Fetch live fare & travel estimate whenever parameters change
  useEffect(() => {
    if (!open || (!appointment?.id && !effectiveFacilityId)) return;
    let active = true;
    estimateMut
      .mutateAsync({
        appointment_id: appointment?.id ?? null,
        facility_id: appointment?.id ? null : effectiveFacilityId,
        pickup_area_id: effectivePickupAreaId,
        round_trip: roundTrip,
        needs_wheelchair: needsWheelchair,
        needs_oxygen: needsOxygen,
        attendant_count: attendantCount,
      })
      .then((res) => {
        if (!active) return;
        setEstimate(res);
        if (!vehicleTouched && res.recommended_vehicle) {
          setVehicleType(res.recommended_vehicle);
        }
        if (!timeTouched && res.recommended_pickup_at) {
          setPickupTime(toLocalDateTimeInput(res.recommended_pickup_at));
        }
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [
    open,
    appointment?.id,
    effectiveFacilityId,
    effectivePickupAreaId,
    roundTrip,
    needsWheelchair,
    needsOxygen,
    attendantCount,
  ]);

  const selectedQuote = useMemo(
    () => estimate?.options.find((o) => o.vehicle_type === vehicleType) ?? null,
    [estimate, vehicleType],
  );

  function handleOxygenToggle(checked: boolean) {
    setNeedsOxygen(checked);
    if (checked) {
      setVehicleType("ambulance");
      setVehicleTouched(true);
    }
  }

  function handleWheelchairToggle(checked: boolean) {
    setNeedsWheelchair(checked);
    if (checked && vehicleType === "cng") {
      setVehicleType("car");
      setVehicleTouched(true);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!effectiveFacilityId) {
      setError(L("selectHospital"));
      return;
    }
    if (!pickupAddress.trim()) {
      setError(t(locale, "common.fieldRequired"));
      return;
    }
    const isoPickup = pickupTime ? new Date(pickupTime).toISOString() : null;
    try {
      const created = await createMut.mutateAsync({
        body: {
          appointment_id: appointment?.id ?? null,
          facility_id: appointment?.id ? null : effectiveFacilityId,
          pickup_area_id: effectivePickupAreaId,
          pickup_address: pickupAddress.trim(),
          pickup_phone: pickupPhone.trim(),
          scheduled_pickup_at: isoPickup,
          vehicle_type: vehicleType,
          round_trip: roundTrip,
          needs_wheelchair: needsWheelchair,
          needs_oxygen: needsOxygen,
          attendant_count: attendantCount,
          notes: notes.trim(),
        },
      });
      toast({ message: L("bookedToast") });
      onBooked?.(created);
      onOpenChange(false);
      setPickupAddress("");
      setNotes("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t(locale, "error.generic"));
    }
  }

  const inputCls =
    "min-h-11 w-full rounded-control border border-line-strong bg-paper px-3 py-2 text-dense text-ink focus:border-indigo focus:outline-none";

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        title={L("modalTitle")}
        description={L("modalDescription")}
        closeLabel={t(locale, "common.close")}
        className="md:max-w-2xl"
      >
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          {appointment ? (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-panel border border-indigo/30 bg-indigo-wash/60 p-3.5">
              <div className="min-w-0">
                <p className="m-0 text-caption font-semibold text-indigo">{L("linkedVisit")}</p>
                <p className="m-0 mt-0.5 text-dense font-semibold text-ink">{appointment.facility_name}</p>
                <p className="m-0 text-caption text-ink-muted">
                  {appointment.practitioner_name} · {formatDhakaDateTime(appointment.slot.start, locale)}
                </p>
              </div>
              {estimate?.proximity && (
                <span className="shrink-0 rounded-pill bg-surface px-3 py-1 text-caption font-semibold text-indigo shadow-raised">
                  {isBn ? estimate.proximity.label_bn : estimate.proximity.label_en}
                </span>
              )}
            </div>
          ) : (
            <div className="flex flex-col gap-1.5">
              <label htmlFor="ride-facility" className="text-dense font-semibold text-ink">
                {L("destinationHospital")}
              </label>
              <select
                id="ride-facility"
                value={facilityId}
                onChange={(e) => setFacilityId(e.target.value)}
                className={inputCls}
                required
              >
                <option value="">{L("selectHospital")}</option>
                {(facilities.data ?? []).map((f) => (
                  <option key={f.id} value={f.id}>
                    {isBn && f.name_bn ? `${f.name_bn} (${f.name})` : f.name}
                    {f.area_name ? ` — ${isBn && f.area_name_bn ? f.area_name_bn : f.area_name}` : ""}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Pickup 3-level area selector */}
          <div className="flex flex-col gap-2">
            <span className="flex items-center gap-1.5 text-dense font-semibold text-ink">
              <MapPin aria-hidden className="size-4 text-indigo" />
              {L("pickupLocation")}
            </span>
            <div className="grid gap-2.5 sm:grid-cols-3">
              <select
                aria-label={t(locale, "place.division")}
                value={divisionId}
                onChange={(e) => {
                  setDivisionId(e.target.value);
                  setDistrictId("");
                  setUpazilaId("");
                }}
                className={inputCls}
              >
                <option value="">{t(locale, "place.division")}</option>
                {(divisions.data ?? []).map((a) => (
                  <option key={a.id} value={a.id}>
                    {isBn && a.name_bn ? a.name_bn : a.name_en}
                  </option>
                ))}
              </select>
              <select
                aria-label={t(locale, "place.district")}
                value={districtId}
                disabled={!divisionId}
                onChange={(e) => {
                  setDistrictId(e.target.value);
                  setUpazilaId("");
                }}
                className={cn(inputCls, !divisionId && "opacity-60")}
              >
                <option value="">{t(locale, "place.district")}</option>
                {(districts.data ?? []).map((a) => (
                  <option key={a.id} value={a.id}>
                    {isBn && a.name_bn ? a.name_bn : a.name_en}
                  </option>
                ))}
              </select>
              <select
                aria-label={t(locale, "place.upazila")}
                value={upazilaId}
                disabled={!districtId}
                onChange={(e) => setUpazilaId(e.target.value)}
                className={cn(inputCls, !districtId && "opacity-60")}
              >
                <option value="">{t(locale, "place.upazila")}</option>
                {(upazilas.data ?? []).map((a) => (
                  <option key={a.id} value={a.id}>
                    {isBn && a.name_bn ? a.name_bn : a.name_en}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Address, phone & scheduled pickup time */}
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="flex flex-col gap-1 sm:col-span-2">
              <label htmlFor="ride-pickup-address" className="text-dense font-semibold text-ink">
                {L("pickupAddress")}
              </label>
              <input
                id="ride-pickup-address"
                type="text"
                value={pickupAddress}
                onChange={(e) => setPickupAddress(e.target.value)}
                placeholder={L("pickupAddressPlaceholder")}
                className={inputCls}
                required
              />
            </div>

            <div className="flex flex-col gap-1">
              <label htmlFor="ride-pickup-phone" className="text-dense font-semibold text-ink">
                {L("pickupPhone")}
              </label>
              <input
                id="ride-pickup-phone"
                type="tel"
                value={pickupPhone}
                onChange={(e) => setPickupPhone(e.target.value)}
                placeholder="+8801XXXXXXXXX"
                className={inputCls}
              />
            </div>

            <div className="flex flex-col gap-1">
              <label htmlFor="ride-pickup-time" className="flex items-center gap-1.5 text-dense font-semibold text-ink">
                <CalendarClock aria-hidden className="size-4 text-indigo" />
                {L("pickupTime")}
              </label>
              <input
                id="ride-pickup-time"
                type="datetime-local"
                value={pickupTime}
                onChange={(e) => {
                  setPickupTime(e.target.value);
                  setTimeTouched(true);
                }}
                className={inputCls}
                required
              />
            </div>
          </div>
          {appointment && <p className="m-0 -mt-2 text-caption text-ink-muted">{L("recommendedLead")}</p>}

          {/* Interactive 4-Vehicle Picker */}
          <div className="flex flex-col gap-2">
            <span className="text-dense font-semibold text-ink">{L("vehicleChoice")}</span>
            <div className="grid gap-2.5 sm:grid-cols-2">
              {(estimate?.options ?? [
                { vehicle_type: "cng" as const, name_en: "CNG Auto-Rickshaw", name_bn: "সিএনজি অটোরিকশা", subtitle_en: "Quick & affordable for local visits", subtitle_bn: "কাছাকাছি ক্লিনিকের জন্য সাশ্রয়ী", estimated_fare_bdt: 150, estimated_distance_km: 4.5, estimated_duration_min: 20, max_passengers: 3, supports_wheelchair: false, supports_oxygen: false, compatible: !needsWheelchair && !needsOxygen },
                { vehicle_type: "car" as const, name_en: "Medical AC Car", name_bn: "এসি কার", subtitle_en: "Smooth & comfortable ride", subtitle_bn: "আরামদায়ক এসি গাড়ি", estimated_fare_bdt: 280, estimated_distance_km: 4.5, estimated_duration_min: 18, max_passengers: 4, supports_wheelchair: true, supports_oxygen: false, compatible: !needsOxygen },
                { vehicle_type: "microbus" as const, name_en: "Family Microbus", name_bn: "ফ্যামিলি মাইক্রোবাস", subtitle_en: "Room for family attendants", subtitle_bn: "পরিবারের সঙ্গীসহ যাতায়াত", estimated_fare_bdt: 500, estimated_distance_km: 4.5, estimated_duration_min: 20, max_passengers: 7, supports_wheelchair: true, supports_oxygen: false, compatible: !needsOxygen },
                { vehicle_type: "ambulance" as const, name_en: "Non-Emergency Ambulance", name_bn: "অ্যাম্বুলেন্স (মেডিকেল)", subtitle_en: "Stretcher & oxygen support", subtitle_bn: "স্ট্রেচার ও অক্সিজেন সুবিধাসহ", estimated_fare_bdt: 850, estimated_distance_km: 4.5, estimated_duration_min: 15, max_passengers: 3, supports_wheelchair: true, supports_oxygen: true, compatible: true },
              ]).map((opt) => {
                const selected = vehicleType === opt.vehicle_type;
                const isRec = estimate?.recommended_vehicle === opt.vehicle_type;
                return (
                  <button
                    key={opt.vehicle_type}
                    type="button"
                    disabled={!opt.compatible}
                    onClick={() => {
                      setVehicleType(opt.vehicle_type);
                      setVehicleTouched(true);
                    }}
                    className={cn(
                      "flex flex-col gap-1.5 rounded-panel border p-3.5 text-start transition-colors",
                      selected
                        ? "border-indigo bg-indigo-wash/60 shadow-raised"
                        : "border-line bg-surface hover:bg-sunken/60",
                      !opt.compatible && "cursor-not-allowed opacity-45",
                    )}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span
                          className={cn(
                            "flex size-8 shrink-0 items-center justify-center rounded-control",
                            selected ? "bg-indigo text-primary-foreground" : "bg-sunken text-ink",
                          )}
                        >
                          <VehicleIcon type={opt.vehicle_type} className="size-4" />
                        </span>
                        <div>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="text-dense font-semibold text-ink">
                              {isBn ? opt.name_bn : opt.name_en}
                            </span>
                            {isRec && (
                              <span className="rounded-pill bg-paddy px-2 py-0.5 text-[11px] font-semibold text-ink">
                                {L("recommended")}
                              </span>
                            )}
                          </div>
                          <p className="m-0 text-caption text-ink-muted">{isBn ? opt.subtitle_bn : opt.subtitle_en}</p>
                        </div>
                      </div>
                      <span className="shrink-0 text-subheading font-semibold text-indigo">
                        ৳{formatDisplayNumber(opt.estimated_fare_bdt, locale)}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-caption text-ink-muted">
                      <span>
                        ~{formatDisplayNumber(opt.estimated_distance_km, locale)} {isBn ? "কিমি" : "km"} · ~
                        {formatDisplayNumber(opt.estimated_duration_min, locale)} {isBn ? "মিনিট" : "min"}
                      </span>
                      {selected && (
                        <span className="inline-flex items-center gap-1 font-semibold text-indigo">
                          <Check aria-hidden className="size-3.5" />
                        </span>
                      )}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Accessibility & Trip Options */}
          <div className="flex flex-col gap-2.5 rounded-panel border border-line bg-sunken/60 p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-dense font-semibold text-ink">{L("optionsHeading")}</span>
              <label className="flex items-center gap-2 text-caption font-medium text-ink">
                <span>{L("passengers")}</span>
                <select
                  value={attendantCount}
                  onChange={(e) => setAttendantCount(Number(e.target.value))}
                  className="min-h-9 rounded-control border border-line-strong bg-surface px-2 text-dense text-ink"
                >
                  {[1, 2, 3, 4, 5].map((n) => (
                    <option key={n} value={n}>
                      {formatDisplayNumber(n, locale)}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <label className="flex cursor-pointer items-start gap-2.5 text-dense text-ink">
              <input
                type="checkbox"
                checked={roundTrip}
                onChange={(e) => setRoundTrip(e.target.checked)}
                className="mt-1 size-4 accent-indigo"
              />
              <span>{L("roundTrip")}</span>
            </label>
            <label className="flex cursor-pointer items-start gap-2.5 text-dense text-ink">
              <input
                type="checkbox"
                checked={needsWheelchair}
                onChange={(e) => handleWheelchairToggle(e.target.checked)}
                className="mt-1 size-4 accent-indigo"
              />
              <span>{L("wheelchair")}</span>
            </label>
            <label className="flex cursor-pointer items-start gap-2.5 text-dense text-ink">
              <input
                type="checkbox"
                checked={needsOxygen}
                onChange={(e) => handleOxygenToggle(e.target.checked)}
                className="mt-1 size-4 accent-indigo"
              />
              <span>{L("oxygen")}</span>
            </label>
          </div>

          {/* Non-clinical pickup notes */}
          <div className="flex flex-col gap-1">
            <label htmlFor="ride-notes" className="text-dense font-semibold text-ink">
              {L("notesLabel")}
            </label>
            <input
              id="ride-notes"
              type="text"
              maxLength={300}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder={L("notesPlaceholder")}
              className={inputCls}
            />
          </div>

          {/* Privacy guarantee (INV-6) */}
          <p className="m-0 flex items-start gap-2 rounded-control bg-positive-wash/70 px-3 py-2 text-caption text-positive">
            <ShieldCheck aria-hidden className="mt-0.5 size-4 shrink-0" />
            <span>{L("privacyNote")}</span>
          </p>

          {error && <Alert tone="attention" title={error} />}

          {/* Summary & Submit Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3">
            <div>
              <span className="block text-caption text-ink-muted">{L("estimatedFare")}</span>
              <span className="text-heading font-semibold text-indigo">
                ৳{formatDisplayNumber(selectedQuote?.estimated_fare_bdt ?? 150, locale)}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button type="button" variant="secondary" onClick={() => onOpenChange(false)}>
                {t(locale, "common.close")}
              </Button>
              <Button type="submit" variant="primary" disabled={createMut.isPending}>
                {createMut.isPending ? L("booking") : L("confirmBooking")}
              </Button>
            </div>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
