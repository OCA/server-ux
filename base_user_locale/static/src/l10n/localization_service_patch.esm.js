import {localization} from "@web/core/l10n/localization";
import {localizationService} from "@web/core/l10n/localization_service";
import {patch} from "@web/core/utils/patch";
import {session} from "@web/session";
import {strftimeToLuxonFormat} from "@web/core/l10n/dates";

patch(localizationService, {
    async start() {
        const result = await super.start(...arguments);
        const overrides = session.lang_parameters_overrides;
        if (overrides) {
            // The service can reassign the localization again once it refreshed
            // the cached translations, so the overrides are kept as accessors.
            const dateFormat = overrides.date_format
                ? strftimeToLuxonFormat(overrides.date_format)
                : null;
            const timeFormat = overrides.time_format
                ? strftimeToLuxonFormat(overrides.time_format)
                : null;
            const forced = {
                dateFormat,
                timeFormat,
                decimalPoint: overrides.decimal_point,
                thousandsSep: overrides.thousands_sep,
                weekStart: overrides.week_start,
            };
            const loaded = {...localization};
            for (const [key, value] of Object.entries(forced)) {
                Object.defineProperty(localization, key, {
                    configurable: true,
                    enumerable: true,
                    get: () => value ?? loaded[key],
                    set: (newValue) => {
                        loaded[key] = newValue;
                    },
                });
            }
            Object.defineProperty(localization, "dateTimeFormat", {
                configurable: true,
                enumerable: true,
                get: () => `${localization.dateFormat} ${localization.timeFormat}`,
                set: () => {
                    // Derived from the date and time formats
                },
            });
        }
        return result;
    },
});
