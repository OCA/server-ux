import {strftimeToLuxonFormat} from "@web/core/l10n/dates";
import {localization} from "@web/core/l10n/localization";
import {LocalizationPlugin} from "@web/core/l10n/localization_plugin";
import {patch} from "@web/core/utils/patch";
import {session} from "@web/session";

patch(LocalizationPlugin.prototype, {
    updateTranslations(result) {
        super.updateTranslations(result);
        const overrides = session.lang_parameters_overrides;
        if (!overrides) {
            return;
        }
        const dateFormat = overrides.date_format
            ? strftimeToLuxonFormat(overrides.date_format)
            : localization.dateFormat;
        const timeFormat = overrides.time_format
            ? strftimeToLuxonFormat(overrides.time_format)
            : localization.timeFormat;
        Object.assign(localization, {
            dateFormat,
            timeFormat,
            dateTimeFormat: `${dateFormat} ${timeFormat}`,
            decimalPoint: overrides.decimal_point ?? localization.decimalPoint,
            thousandsSep: overrides.thousands_sep ?? localization.thousandsSep,
            weekStart: overrides.week_start ?? localization.weekStart,
        });
    },
});
