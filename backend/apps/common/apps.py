from django.apps import AppConfig


class CommonConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.common"

    def ready(self):
        # Load each app's OpenAPI docs (apps/<app>/openapi*.py). Those modules attach
        # @extend_schema data to the plain APIViews. Docs only, runtime is unchanged.
        import importlib
        import pkgutil

        from django.apps import apps as registry

        for config in registry.get_app_configs():
            if not config.name.startswith("apps."):
                continue
            for module in pkgutil.iter_modules([config.path]):
                if module.name == "openapi" or module.name.startswith("openapi_"):
                    importlib.import_module(f"{config.name}.{module.name}")
