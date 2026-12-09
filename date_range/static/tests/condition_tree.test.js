/* Copyright 2026 Tecnativa - Carlos Lopez
 * License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl). */
import {describe, expect, test} from "@odoo/hoot";
import {
    domainFromTreeDateRange,
    restoreDateRangeOperators,
    treeFromDomainDateRange,
} from "@date_range/js/condition_tree.esm";

const DATE_RANGES = [
    {
        id: 1,
        name: "2020",
        date_start: "2020-01-01",
        date_end: "2020-12-31",
        type_id: [7, "Fiscal Year"],
    },
];

const OPTIONS = {
    dateRanges: DATE_RANGES,
    getFieldDef: (path) =>
        path === "date" ? {name: "date", type: "date"} : {name: path, type: "char"},
};

describe("date_range condition tree", () => {
    test("domain matching a date range becomes a daterange condition", () => {
        const domain = `["&", ("date", "<=", "2020-12-31"), ("date", ">=", "2020-01-01")]`;
        const tree = treeFromDomainDateRange(domain, OPTIONS);
        expect(tree.type).toBe("condition");
        expect(tree.operator).toBe("daterange_7");
        expect(tree.value).toEqual(["2020-12-31", "2020-01-01"]);
        expect(domainFromTreeDateRange(tree)).toBe(domain);
    });

    test("domain not matching any date range is kept as it is", () => {
        const domain = `["&", ("date", "<=", "2020-06-30"), ("date", ">=", "2020-01-01")]`;
        const tree = treeFromDomainDateRange(domain, OPTIONS);
        expect(tree.type).toBe("connector");
        expect(tree.children.map((c) => c.operator)).toEqual(["<=", ">="]);
        expect(domainFromTreeDateRange(tree)).toBe(domain);
    });

    test("generic daterange operator is restored from the previous tree", () => {
        const domain = `["&", ("date", "<=", "2020-12-31"), ("date", ">=", "2020-01-01")]`;
        const previousTree = {
            ...treeFromDomainDateRange(domain, OPTIONS),
            operator: "daterange",
        };
        const tree = treeFromDomainDateRange(domain, OPTIONS);
        restoreDateRangeOperators(tree, previousTree);
        expect(tree.operator).toBe("daterange");
    });
});
