import {createDateRangeOperators, domainFromTreeDateRange} from "./condition_tree.esm";
import {providePlugins, usePlugin} from "@odoo/owl";
import {DateRangePlugin} from "./date_range_plugin.esm";
import {Domain} from "@web/core/domain";
import {DomainSelector} from "@web/core/domain_selector/domain_selector";
import {patch} from "@web/core/utils/patch";

const ARCHIVED_DOMAIN = `[("active", "in", [True, False])]`;

patch(DomainSelector.prototype, {
    setup() {
        super.setup();
        providePlugins([DateRangePlugin]);
        this.dateRangePlugin = usePlugin(DateRangePlugin);
    },

    get dateRanges() {
        return this.dateRangePlugin.dateRanges;
    },

    get dateRangeTypes() {
        return this.dateRangePlugin.dateRangeTypes;
    },

    async onPropsUpdated(p) {
        // First call the parent method to handle the standard domain processing
        await super.onPropsUpdated.apply(this, arguments);
        // If we have a valid tree, apply our date range enhancements
        if (this.tree) {
            const [getFieldDef] = await Promise.all([
                this.treeProcessor.makeGetFieldDef(p.resModel, this.tree),
                this.dateRangePlugin.loaded,
            ]);
            this.tree = createDateRangeOperators(this.tree, {
                getFieldDef,
                dateRanges: this.dateRanges,
            });
        }
    },
    getOperatorEditorInfo(fieldDef) {
        const info = super.getOperatorEditorInfo(fieldDef);
        const dateRanges = this.dateRanges;
        const dateRangeTypes = this.dateRangeTypes.filter((dt) => dt.date_ranges_exist);
        patch(info, {
            extractProps({value: [operator]}) {
                const props = super.extractProps.apply(this, arguments);
                const isDateField =
                    fieldDef &&
                    (fieldDef.type === "date" || fieldDef.type === "datetime");
                const hasDateRanges = isDateField && dateRanges.length;
                const hasDateRangeTypes = isDateField && dateRangeTypes.length;

                if (hasDateRanges) {
                    if (operator.includes("daterange")) {
                        props.options.pop();
                    }
                    if (operator === "daterange") {
                        props.value = "daterange";
                    }
                    props.options.push(["daterange", "daterange"]);
                }

                if (hasDateRangeTypes) {
                    const selectedDateRange = dateRangeTypes.find(
                        (rangeType) =>
                            rangeType.id === Number(operator.split("daterange_")[1])
                    );

                    if (selectedDateRange) {
                        props.value = operator;
                    }

                    props.options.push(
                        ...dateRangeTypes.map((rangeType) => [
                            `daterange_${rangeType.id}`,
                            `in ${rangeType.name}`,
                        ])
                    );
                }

                return props;
            },
        });
        return info;
    },
    update(tree) {
        const archiveDomain = this.includeArchived ? ARCHIVED_DOMAIN : `[]`;
        const domain = tree
            ? Domain.and([domainFromTreeDateRange(tree), archiveDomain]).toString()
            : archiveDomain;
        this.props.update(domain);
    },
});
