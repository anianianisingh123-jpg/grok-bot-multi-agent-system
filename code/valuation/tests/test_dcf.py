"""Math tests. No network and no filings."""

from __future__ import annotations

import unittest

from valuation.dcf import (
    discount_cash_flows,
    discounted_cash_flow,
    fade_growth_rates,
    margin_path,
    project_fading_fcf,
    project_fcf,
    project_margin_fcf,
    terminal_value,
    upside_pct,
)


class ProjectFcfTests(unittest.TestCase):
    def test_growth_compounds_from_year_one(self):
        self.assertEqual(project_fcf(100, 0.0, 3), [100, 100, 100])
        self.assertAlmostEqual(project_fcf(100, 0.10, 1)[0], 110)
        self.assertAlmostEqual(project_fcf(100, 0.10, 3)[2], 133.1)

    def test_decline_is_allowed(self):
        self.assertAlmostEqual(project_fcf(100, -0.5, 1)[0], 50)


class FadeAndMarginTests(unittest.TestCase):
    def test_growth_fades_in_a_straight_line_from_the_near_term_rate(self):
        self.assertEqual(fade_growth_rates(0.10, 0.04, 3), [0.10, 0.07, 0.04])
        cash_flows, details = project_fading_fcf(100, 0.10, 0.04, 3)
        self.assertAlmostEqual(cash_flows[0], 110)
        self.assertAlmostEqual(cash_flows[1], 117.7)
        self.assertAlmostEqual(cash_flows[2], 122.408)
        self.assertEqual([row["growth_rate"] for row in details], [0.10, 0.07, 0.04])

    def test_one_year_cannot_fade(self):
        with self.assertRaises(ValueError):
            fade_growth_rates(0.10, 0.04, 1)

    def test_margin_path_runs_from_the_start_margin_to_the_end_margin(self):
        self.assertEqual(margin_path(0.10, 0.20, 1), [0.10])
        self.assertEqual(margin_path(0.10, 0.20, 3)[0], 0.10)
        self.assertAlmostEqual(margin_path(0.10, 0.20, 3)[1], 0.15)
        self.assertEqual(margin_path(0.10, 0.20, 3)[2], 0.20)
        cash_flows, details = project_margin_fcf(1000, 0.10, 0.20, 0.30, 2)
        # Year 1: revenue 1,100 at 20%. Year 2: revenue 1,210 at 30%.
        self.assertAlmostEqual(details[0]["revenue"], 1100)
        self.assertAlmostEqual(cash_flows[0], 220)
        self.assertAlmostEqual(details[1]["revenue"], 1210)
        self.assertAlmostEqual(cash_flows[1], 363)

    def test_fading_path_discounts_with_the_terminal_growth_rate(self):
        # Year-1 growth 10%, year-2 growth 0%. FCF is 110, then 110.
        # Terminal value at 0% growth is 110 / 0.10 = 1,100.
        # Present value is 110/1.1 + (110 + 1,100)/1.21 = 1,100.
        cash_flows, details = project_fading_fcf(100, 0.10, 0.0, 2)
        valued = discount_cash_flows(
            cash_flows,
            discount_rate=0.10,
            terminal_growth=0.0,
            net_debt=0,
            shares=1,
            details=details,
        )
        self.assertAlmostEqual(valued["intrinsic_value_per_share"], 1100)
        self.assertAlmostEqual(valued["terminal_value_share_of_ev"], (1100 / 1.21) / 1100)

    def test_margin_path_discounts_the_same_way_as_an_explicit_cash_flow(self):
        # Flat revenue of 1,000. Margin 10% then 20%. Discount 10%, no terminal growth.
        # FCF 100 and 200. Terminal value 2,000. Equity value 1,909.0909...
        cash_flows, details = project_margin_fcf(1000, 0.0, 0.10, 0.20, 2)
        valued = discount_cash_flows(
            cash_flows,
            discount_rate=0.10,
            terminal_growth=0.0,
            net_debt=0,
            shares=1,
            details=details,
        )
        self.assertAlmostEqual(cash_flows[0], 100)
        self.assertAlmostEqual(cash_flows[1], 200)
        self.assertAlmostEqual(valued["intrinsic_value_per_share"], 1909.090909, places=4)

    def test_constant_growth_still_matches_the_single_stage_result(self):
        single = discounted_cash_flow(
            100,
            growth_rate=0.0,
            years=1,
            discount_rate=0.10,
            terminal_growth=0.0,
            net_debt=200,
            shares=10,
        )
        path = discount_cash_flows(
            project_fcf(100, 0.0, 1),
            discount_rate=0.10,
            terminal_growth=0.0,
            net_debt=200,
            shares=10,
        )
        self.assertEqual(single, path)


class TerminalValueTests(unittest.TestCase):
    def test_gordon_growth_uses_the_year_after_the_explicit_forecast(self):
        # 1,210 growing 2.5% is 1,240.25, divided by 0.09 - 0.025.
        self.assertAlmostEqual(terminal_value(1210, 0.025, 0.09), 1210 * 1.025 / 0.065)

    def test_discount_rate_must_exceed_terminal_growth(self):
        with self.assertRaises(ValueError):
            terminal_value(100, 0.09, 0.09)


class DiscountedCashFlowTests(unittest.TestCase):
    def test_one_year_zero_growth_lands_on_a_round_enterprise_value(self):
        # FCF1 = 100. Terminal value = 100 / 0.10 = 1,000.
        # Present value = 1,100 / 1.10 = 1,000.
        valued = discounted_cash_flow(
            100,
            growth_rate=0.0,
            years=1,
            discount_rate=0.10,
            terminal_growth=0.0,
            net_debt=200,
            shares=10,
        )
        self.assertAlmostEqual(valued["enterprise_value"], 1000)
        self.assertAlmostEqual(valued["equity_value"], 800)
        self.assertAlmostEqual(valued["intrinsic_value_per_share"], 80)
        self.assertAlmostEqual(valued["terminal_value_share_of_ev"], 0.909090909, places=6)
        self.assertAlmostEqual(upside_pct(80, 50), 60)

    def test_terminal_share_can_sit_below_the_warning_line(self):
        # Terminal growth of -50% keeps most of the value in the explicit year.
        valued = discounted_cash_flow(
            100,
            growth_rate=0.0,
            years=1,
            discount_rate=0.10,
            terminal_growth=-0.50,
            net_debt=0,
            shares=1,
        )
        self.assertLess(valued["terminal_value_share_of_ev"], 0.60)

    def test_net_cash_increases_equity_value(self):
        valued = discounted_cash_flow(
            100,
            growth_rate=0.0,
            years=1,
            discount_rate=0.10,
            terminal_growth=0.0,
            net_debt=-100,
            shares=10,
        )
        self.assertAlmostEqual(valued["equity_value"], 1100)
        self.assertAlmostEqual(valued["intrinsic_value_per_share"], 110)

    def test_same_inputs_produce_the_same_result(self):
        kwargs = dict(
            growth_rate=0.04,
            years=5,
            discount_rate=0.09,
            terminal_growth=0.025,
            net_debt=10,
            shares=2,
        )
        self.assertEqual(discounted_cash_flow(80, **kwargs), discounted_cash_flow(80, **kwargs))


if __name__ == "__main__":
    unittest.main()
