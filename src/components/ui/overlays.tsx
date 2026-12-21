"use client";

import React from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";
import * as AlertDialogPrimitive from "@radix-ui/react-alert-dialog";
import * as DropdownPrimitive from "@radix-ui/react-dropdown-menu";
import * as TooltipPrimitive from "@radix-ui/react-tooltip";
import { X } from "lucide-react";
import { cn } from "../../lib/cn";
import { buttonVariants } from "./button";

const anim =
  "data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=open]:fade-in-0 data-[state=closed]:fade-out-0 " +
  "[animation-duration:var(--motion-state-duration)]";
const overlay = cn("fixed inset-0 z-[60] bg-ink/55 backdrop-blur-[1px]", anim);
const panelBase = "fixed z-[60] bg-surface text-ink shadow-float outline-none";

const dialogPosition =
  "inset-x-0 bottom-0 flex max-h-[88dvh] flex-col overflow-y-auto rounded-t-tile border-t border-line p-5 " +
  "md:inset-auto md:start-1/2 md:top-1/2 md:w-full md:max-w-lg md:-translate-x-1/2 md:-translate-y-1/2 md:rounded-tile md:border rtl:md:translate-x-1/2";

export const Dialog = DialogPrimitive.Root;
export const DialogTrigger = DialogPrimitive.Trigger;
export const DialogClose = DialogPrimitive.Close;

export function DialogContent({
  className,
  children,
  title,
  description,
  closeLabel,
}: {
  className?: string;
  children: React.ReactNode;
  title: string;
  description?: string;
  closeLabel: string;
}) {
  return (
    <DialogPrimitive.Portal>
      <DialogPrimitive.Overlay className={overlay} />
      <DialogPrimitive.Content className={cn(panelBase, dialogPosition, className)}>
        <DialogPrimitive.Title className="m-0 mb-1 pe-10 text-heading font-semibold">{title}</DialogPrimitive.Title>
        {description ? (
          <DialogPrimitive.Description className="m-0 mb-4 text-dense text-ink-muted">{description}</DialogPrimitive.Description>
        ) : (
          <DialogPrimitive.Description className="sr-only">{title}</DialogPrimitive.Description>
        )}
        {children}
        <DialogPrimitive.Close
          aria-label={closeLabel}
          className="absolute end-3 top-3 flex size-11 items-center justify-center rounded-control text-ink-muted hover:bg-sunken"
        >
          <X aria-hidden className="size-5" />
        </DialogPrimitive.Close>
      </DialogPrimitive.Content>
    </DialogPrimitive.Portal>
  );
}

export function SheetContent({
  className,
  children,
  title,
  description,
  closeLabel,
  side = "bottom",
  variant = "surface",
}: {
  className?: string;
  children: React.ReactNode;
  title: string;
  description?: string;
  closeLabel: string;
  side?: "bottom" | "right";
  variant?: "surface" | "brand";
}) {
  const isBrand = variant === "brand";
  return (
    <DialogPrimitive.Portal>
      <DialogPrimitive.Overlay className={overlay} />
      <DialogPrimitive.Content
        className={cn(
          "fixed z-[60] shadow-float outline-none",
          isBrand ? "bg-brand text-brand-foreground" : "bg-surface text-ink",
          side === "bottom"
            ? "inset-x-0 bottom-0 max-h-[88dvh] overflow-y-auto rounded-t-tile p-5"
            : "inset-y-0 end-0 flex h-dvh w-full max-w-[300px] flex-col overflow-y-auto",
          !isBrand && side === "right" && "p-5",
          className,
        )}
      >
        <DialogPrimitive.Title className={isBrand ? "sr-only" : "m-0 mb-1 pe-10 text-heading font-semibold"}>
          {title}
        </DialogPrimitive.Title>
        {description ? (
          <DialogPrimitive.Description className={isBrand ? "sr-only" : "m-0 mb-4 text-dense text-ink-muted"}>
            {description}
          </DialogPrimitive.Description>
        ) : (
          <DialogPrimitive.Description className="sr-only">{title}</DialogPrimitive.Description>
        )}
        {children}
        <DialogPrimitive.Close
          aria-label={closeLabel}
          className={cn(
            "absolute end-3 top-3 z-10 flex size-10 items-center justify-center rounded-pill transition-colors",
            isBrand
              ? "text-brand-foreground hover:bg-surface/15"
              : "text-ink-muted hover:bg-sunken",
          )}
        >
          <X aria-hidden className="size-5" />
        </DialogPrimitive.Close>
      </DialogPrimitive.Content>
    </DialogPrimitive.Portal>
  );
}

export const AlertDialog = AlertDialogPrimitive.Root;
export const AlertDialogTrigger = AlertDialogPrimitive.Trigger;
export const AlertDialogCancel = AlertDialogPrimitive.Cancel;
export const AlertDialogAction = AlertDialogPrimitive.Action;

export function AlertDialogContent({
  title,
  description,
  children,
  className,
}: {
  title: string;
  description: string;
  children?: React.ReactNode;
  className?: string;
}) {
  return (
    <AlertDialogPrimitive.Portal>
      <AlertDialogPrimitive.Overlay className={overlay} />
      <AlertDialogPrimitive.Content className={cn(panelBase, dialogPosition, anim, className)}>
        <AlertDialogPrimitive.Title className="m-0 mb-1 text-heading font-semibold">{title}</AlertDialogPrimitive.Title>
        <AlertDialogPrimitive.Description className="m-0 mb-4 text-dense text-ink-muted">{description}</AlertDialogPrimitive.Description>
        {children}
      </AlertDialogPrimitive.Content>
    </AlertDialogPrimitive.Portal>
  );
}

export const DropdownMenu = DropdownPrimitive.Root;
export const DropdownMenuTrigger = DropdownPrimitive.Trigger;

export function DropdownMenuContent({ className, ...props }: React.ComponentProps<typeof DropdownPrimitive.Content>) {
  return (
    <DropdownPrimitive.Portal>
      <DropdownPrimitive.Content
        sideOffset={6}
        className={cn("z-50 min-w-48 rounded-panel border border-line bg-surface p-1 text-dense shadow-float", anim, className)}
        {...props}
      />
    </DropdownPrimitive.Portal>
  );
}

export function DropdownMenuItem({ className, ...props }: React.ComponentProps<typeof DropdownPrimitive.Item>) {
  return (
    <DropdownPrimitive.Item
      className={cn(
        "flex min-h-11 cursor-pointer items-center gap-2 rounded-control px-3 outline-none data-[highlighted]:bg-indigo-wash data-[disabled]:opacity-40",
        className,
      )}
      {...props}
    />
  );
}

export const TooltipProvider = TooltipPrimitive.Provider;
export const Tooltip = TooltipPrimitive.Root;
export const TooltipTrigger = TooltipPrimitive.Trigger;
export function TooltipContent({ className, ...props }: React.ComponentProps<typeof TooltipPrimitive.Content>) {
  return (
    <TooltipPrimitive.Portal>
      <TooltipPrimitive.Content
        sideOffset={6}
        className={cn("z-50 rounded-control bg-indigo-deep px-2 py-1 text-caption text-brand-foreground", className)}
        {...props}
      />
    </TooltipPrimitive.Portal>
  );
}

export const alertCancelClass = buttonVariants({ variant: "secondary" });
export const alertActionClass = (destructive: boolean) => buttonVariants({ variant: destructive ? "danger" : "primary" });
