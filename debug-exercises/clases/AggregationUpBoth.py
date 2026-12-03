import pandas as pd
from typing import Union

from ...utils.decorators import verbose, custom_verbose

from ...exception.MaxAggregationRecursivityReached import (
    MaxAggregationRecursivityReached,
)

from ..AggregationStrategy import AggregationStrategy
from .AggregationUpPeriods import AggregationUpPeriods
from .AggregationUpPerimeters import AggregationUpPerimeters


class AggregationUpBoth(AggregationStrategy):
    """
    Aggregation strategy to aggregate children values up by both perimeters and periods trees.

    This class implements the `_aggregate_recursively` method to perform aggregation
    of children values up by both the perimeters and periods trees.

    Inherits from:
        AggregationStrategy: Abstract base class for different aggregation strategies.
    """

    @staticmethod
    def AGG_TYPE() -> str:
        return "up-both"

    def _aggregate_recursively(
        self,
        period_id: Union[int, str],
        perimeter_id: Union[int, str],
        year: Union[int, str],
        indicator_id: Union[int, str],
    ) -> Union[int, float, str, bool, None]:
        """
        Aggregates children values UP by adding up the values in both the perimeters and periods trees.

        Args:
            period_id (Union[int, str]): The ID of the period for aggregation.
            perimeter_id (Union[int, str]): The ID of the perimeter for aggregation.
            year (Union[int, str]): The year for aggregation.
            indicator_id (Union[int, str]): The ID of the indicator for aggregation.

        Returns:
            int | float | str | bool | None: The aggregated value, or None if not found.

        This method aggregates the values from children perimeters and periods up the trees
        by summing their values until a valid value is found or the trees are exhausted.
        """

        if self.data.has_manual_value(period_id, perimeter_id, year, indicator_id):
            manual_value = self.data.get_manual_value(period_id, perimeter_id, year, indicator_id)

            if pd.isna(manual_value):
                return None

            return manual_value

        if not self.indicators.exist(indicator_id):
            return None

        if not self.indicators.is_calculated(indicator_id):
            return self.__aggregate_up_both_non_calculated_indicator(
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=indicator_id,
            )

        # Is calculated, then aggregate the non calculated one's and evaluate the formula
        related_indicators = self.indicators.get_related_indicator_ids(
            indicator_ref=indicator_id
        )
        non_calculated_values = dict()

        for related_indicator_id in related_indicators:
            if self.indicators.is_calculated(related_indicator_id):
                continue

            up_result = None

            if self.AGG_TYPE() == self.indicators.get_agg_type(
                indicator_ref=related_indicator_id,
                perimeter_id=perimeter_id,
                period_id=period_id,
                year=year
            ):
                up_result = self.__aggregate_up_both_non_calculated_indicator(
                    period_id=period_id,
                    perimeter_id=perimeter_id,
                    year=year,
                    indicator_id=related_indicator_id,
                )
            else:
                up_result = self._aggregate_dependant_indicator(
                    period_id=period_id,
                    perimeter_id=perimeter_id,
                    year=year,
                    indicator_id=related_indicator_id,
                )

            # Can not calculate None values in a formula
            if pd.isna(up_result):
                return None

            non_calculated_values[related_indicator_id] = up_result

        result = self.indicators.evaluate_formula(
            indicator_ref=indicator_id, values_dict=non_calculated_values
        )

        if pd.isna(result):
            return None

        return result

    @verbose
    def __aggregate_up_both_non_calculated_indicator(
        self,
        period_id: Union[int, str],
        perimeter_id: Union[int, str],
        year: Union[int, str],
        indicator_id: Union[int, str]
    ) -> Union[int, float, str, bool, None]:
        agg_mode = self.__get_aggregation_mode(
            period_id=period_id,
            perimeter_id=perimeter_id,
            year=year,
            indicator_id=indicator_id,
        )

        if agg_mode is None:
            return None

        if agg_mode == 'only-periods':
            periods_strategy = self.__build_aggregation_up_periods_strategy()
            return periods_strategy.aggregate(
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=indicator_id,
            )

        if agg_mode == 'only-perimeters':
            perimeters_strategy = self.__build_aggregation_up_perimeters_strategy()
            return perimeters_strategy.aggregate(
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=indicator_id,
            )

        if agg_mode != 'default':
            raise Exception(
                f'AggregationUpBoth :: Getting an invalid aggregation_mode '
                f'({agg_mode}) from __get_aggregation_mode()'
            )

        # Has data in child periods and child perimeters at the same time.
        priority = self.settings.get_priority_in_both_aggregation_strategies()
        if priority == 'periods':
            return self.__aggregate_up_both_non_calculated_indicator_priority_periods(
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=indicator_id
            )
        else:
            return self.__aggregate_up_both_non_calculated_indicator_priority_perimeters(
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=indicator_id
            )

    @verbose
    def __aggregate_up_both_non_calculated_indicator_priority_periods(
        self,
        period_id: Union[int, str],
        perimeter_id: Union[int, str],
        year: Union[int, str],
        indicator_id: Union[int, str]
    ) -> Union[int, float, str, bool, None]:
        # Has data in childs, first try to aggregate periods up into the current perimeter
        periods_strategy = self.__build_aggregation_up_periods_strategy()
        value_up_by_periods_tree = periods_strategy.aggregate(
            period_id=period_id,
            perimeter_id=perimeter_id,
            year=year,
            indicator_id=indicator_id,
        )

        if pd.notna(value_up_by_periods_tree):
            return value_up_by_periods_tree

        # AVG / Last Period -> Try to aggregate up by periods for each child perimeter.
        has_periods_avg_or_last_subtype = self.indicators.get_agg_periods_type(indicator_id) is not None
        perimeters_strategy = self.__build_aggregation_up_perimeters_strategy()

        if has_periods_avg_or_last_subtype:
            try:
                value = self.__aggregate_periods_for_each_perimeter(
                    periods_strategy=periods_strategy,
                    perimeters_strategy=perimeters_strategy,
                    period_id=period_id,
                    perimeter_id=perimeter_id,
                    year=year,
                    indicator_id=indicator_id,
                )

                if pd.notna(value):
                    return value

                # If none, try to aggregate by perimeters in the next sentences
            except MaxAggregationRecursivityReached as exception:
                raise MaxAggregationRecursivityReached(
                    str(exception)
                    + f" Trying to aggregate the indicator {indicator_id} at Period: {period_id}, "
                    f"Perimeter: {perimeter_id}, Year: {year}."
                )

        # Aggregate values at the same period but different child perimeters
        value_up_by_perimeters_tree = perimeters_strategy.aggregate(
            period_id=period_id,
            perimeter_id=perimeter_id,
            year=year,
            indicator_id=indicator_id,
        )

        if pd.notna(value_up_by_perimeters_tree):
            return value_up_by_perimeters_tree

        if has_periods_avg_or_last_subtype:
            return None # If reached this point it can not be aggregated for last / avg

        # Default
        # There is no child perimeter / period coincidence
        # Try to aggregate up by perimeters summing each child period aggregation.
        try:
            value = self.__sum_perimeter_aggregations_for_each_child_period(
                perimeters_strategy=perimeters_strategy,
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=indicator_id,
            )

            if pd.isna(value):
                return None

            return value
        except MaxAggregationRecursivityReached as exception:
            raise MaxAggregationRecursivityReached(
                str(exception)
                + f" Trying to aggregate the indicator {indicator_id} at Period: {period_id}, "
                f"Perimeter: {perimeter_id}, Year: {year}."
            )

    @verbose
    def __aggregate_up_both_non_calculated_indicator_priority_perimeters(
        self,
        period_id: Union[int, str],
        perimeter_id: Union[int, str],
        year: Union[int, str],
        indicator_id: Union[int, str]
    ) -> Union[int, float, str, bool, None]:
        # Has data in childs, first try to aggregate perimeters up into the current period
        perimeters_strategy = self.__build_aggregation_up_perimeters_strategy()
        value_up_by_perimeters_tree = perimeters_strategy.aggregate(
            period_id=period_id,
            perimeter_id=perimeter_id,
            year=year,
            indicator_id=indicator_id,
        )

        if pd.notna(value_up_by_perimeters_tree):
            return value_up_by_perimeters_tree


        # AVG / Last Period -> Try to aggregate up by periods for each child perimeter.
        has_periods_avg_or_last_subtype = self.indicators.get_agg_periods_type(indicator_id) is not None
        periods_strategy = self.__build_aggregation_up_periods_strategy()

        if has_periods_avg_or_last_subtype:
            try:
                value = self.__aggregate_periods_for_each_perimeter(
                    periods_strategy=periods_strategy,
                    perimeters_strategy=perimeters_strategy,
                    period_id=period_id,
                    perimeter_id=perimeter_id,
                    year=year,
                    indicator_id=indicator_id,
                )

                if pd.notna(value):
                    return value

                # If none, try to aggregate by perimeters in the next sentences
            except MaxAggregationRecursivityReached as exception:
                raise MaxAggregationRecursivityReached(
                    str(exception)
                    + f" Trying to aggregate the indicator {indicator_id} at Period: {period_id}, "
                    f"Perimeter: {perimeter_id}, Year: {year}."
                )

        # Aggregate values at the same perimeter but different child periods
        value_up_by_periods_tree = periods_strategy.aggregate(
            period_id=period_id,
            perimeter_id=perimeter_id,
            year=year,
            indicator_id=indicator_id,
        )

        if pd.notna(value_up_by_periods_tree):
            return value_up_by_periods_tree

        if has_periods_avg_or_last_subtype:
            return None # If reached this point it can not be aggregated for last / avg

        # Default
        # There is no child perimeter / period coincidence
        # Try to aggregate up by perimeters summing each child period aggregation.
        try:
            value = self.__sum_perimeter_aggregations_for_each_child_period(
                perimeters_strategy=perimeters_strategy,
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=indicator_id,
            )

            if pd.isna(value):
                return None

            return value
        except MaxAggregationRecursivityReached as exception:
            raise MaxAggregationRecursivityReached(
                str(exception)
                + f" Trying to aggregate the indicator {indicator_id} at Period: {period_id}, "
                f"Perimeter: {perimeter_id}, Year: {year}."
            )

    @custom_verbose(["perimeters_strategy"])
    def __sum_perimeter_aggregations_for_each_child_period(
        self,
        perimeters_strategy: AggregationUpPerimeters,
        period_id: Union[int, str],
        perimeter_id: Union[int, str],
        year: Union[int, str],
        indicator_id: Union[int, str],
        level: int = 1,
    ):
        if level > self.settings.get_max_agg_recursivity():
            raise MaxAggregationRecursivityReached(
                f"AggregationUpBoth :: Reached max aggregation iterations at {level}. "
                f"Current child period: {period_id} (aggregating perimeters in each child period "
                f"and adding those up)."
            )

        children_period_ids = self.periods.get_children_ids(
            period_id=period_id,
            year=year
        )

        if len(children_period_ids) == 0:
            return None  # Reached last child

        results = []
        for child_period_id in children_period_ids:
            child_period_agg_value = perimeters_strategy.aggregate(
                period_id=child_period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=indicator_id,
            )

            if pd.isna(child_period_agg_value):
                grandson_periods_agg_result_value = (
                    self.__sum_perimeter_aggregations_for_each_child_period(
                        perimeters_strategy=perimeters_strategy,
                        period_id=child_period_id,
                        perimeter_id=perimeter_id,
                        year=year,
                        indicator_id=indicator_id,
                        level=level + 1,
                    )
                )

                if pd.isna(grandson_periods_agg_result_value):
                    continue

                child_period_agg_value = grandson_periods_agg_result_value

            if not pd.isna(child_period_agg_value):
                results.append(child_period_agg_value)

        return sum(results) if results else None

    @custom_verbose(["periods_strategy"])
    def __aggregate_periods_for_each_perimeter(
        self,
        periods_strategy: AggregationUpPeriods,
        perimeters_strategy: AggregationUpPerimeters,
        period_id: Union[int, str],
        perimeter_id: Union[int, str],
        year: Union[int, str],
        indicator_id: Union[int, str],
        level: int = 1,
    ):
        if level > self.settings.get_max_agg_recursivity():
            raise MaxAggregationRecursivityReached(
                f"AggregationUpBoth : Last / AVG Period :: Reached max aggregation iterations at {level}. "
                f"Current child perimeter: {perimeter_id} (aggregating periods in each child perimeter "
                f"and adding those up)."
            )

        children_perimeter_ids = self.perimeters.get_next_level_children_ids(
            perimeter_id=perimeter_id,
            indicator_id=indicator_id
        )

        # Last perimeter
        if len(children_perimeter_ids) == 0:
            return periods_strategy.aggregate(
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=indicator_id,
            )

        results = []
        for child_perimeter_id in children_perimeter_ids:
            child_perimeter_agg_value = periods_strategy.aggregate(
                period_id=period_id,
                perimeter_id=child_perimeter_id,
                year=year,
                indicator_id=indicator_id,
            )

            if pd.isna(child_perimeter_agg_value):
                grandson_perimeters_agg_result_value = (
                    self.__aggregate_periods_for_each_perimeter(
                        periods_strategy=periods_strategy,
                        perimeters_strategy=perimeters_strategy,
                        period_id=period_id,
                        perimeter_id=child_perimeter_id,
                        year=year,
                        indicator_id=indicator_id,
                        level=level + 1,
                    )
                )

                if pd.isna(grandson_perimeters_agg_result_value):
                    continue

                child_perimeter_agg_value = grandson_perimeters_agg_result_value

            if not pd.isna(child_perimeter_agg_value):
                results.append(child_perimeter_agg_value)

        return sum(results) if results else None

    def __build_aggregation_up_periods_strategy(self) -> AggregationUpPeriods:
        strategy = self._get_strategy_by_type('up-periods')

        if strategy is not None:
            return strategy

        period_strategy = AggregationUpPeriods(
            indicators=self.indicators,
            perimeters=self.perimeters,
            periods=self.periods,
            settings=self.settings,
        )
        period_strategy.data = self.data

        # Inherit helpers from parent
        if hasattr(self, "__AggregationStrategy_helper_get_dependant_strategy"):
            period_strategy.configure_get_dependant_strategy_helper(
                self.__AggregationStrategy_helper_get_dependant_strategy # type: ignore
            )

        return period_strategy

    def __build_aggregation_up_perimeters_strategy(self) -> AggregationUpPerimeters:
        strategy = self._get_strategy_by_type('up-perimeters')

        if strategy is not None:
            return strategy

        perimeter_strategy = AggregationUpPerimeters(
            indicators=self.indicators,
            perimeters=self.perimeters,
            periods=self.periods,
            settings=self.settings,
        )
        perimeter_strategy.data = self.data

        # Inherit helpers from parent
        if hasattr(self, "__AggregationStrategy_helper_get_dependant_strategy"):
            perimeter_strategy.configure_get_dependant_strategy_helper(
                self.__AggregationStrategy_helper_get_dependant_strategy # type: ignore
            )

        return perimeter_strategy

    def __get_aggregation_mode(
        self,
        period_id: Union[int, str],
        perimeter_id: Union[int, str],
        year: Union[int, str],
        indicator_id: Union[int, str]
    ) -> Union[int, float, str, bool, None]:
        all_children_perimeter_ids = self.perimeters.get_all_children_ids(
            perimeter_id=perimeter_id,
            indicator_id=indicator_id
        )
        all_children_period_ids = []

        if self.indicators.use_last_period_aggregation(indicator_id):
            all_children_period_ids = self.periods.get_all_children_ids_sorted_by_last_aggregation(
                period_id=period_id,
                year=year
            )
        else:
            all_children_period_ids = self.periods.get_all_children_ids(
                period_id=period_id,
                year=year
            )

        has_child_periods = len(all_children_period_ids) > 0
        has_child_perimeters = len(all_children_perimeter_ids) > 0

        if not has_child_periods and not has_child_perimeters:
            return None

        # Last period
        if not has_child_periods:
            return 'only-perimeters'

        # Last perimeter
        if not has_child_perimeters:
            return 'only-periods'

        all_childs_data = self.data.get_filtered_data_by_periods_and_perimeters(
            filter_period_ids=all_children_period_ids,
            filter_perimeter_ids=all_children_perimeter_ids,
            year=year,
            indicator_id=indicator_id
        )

        # There is data in the child perimeters / periods.
        if not all_childs_data.empty:
            return 'default'

        # There is no data in children periods and perimeters at the same time
        priority = self.settings.get_priority_in_both_aggregation_strategies()
        if priority == 'perimeters':
            child_perimeters_same_period_data = self.data.get_filtered_data_by_perimeters(
                period_id=period_id,
                filter_perimeter_ids=all_children_perimeter_ids,
                year=year,
                indicator_id=indicator_id
            )

            # There is data in the same Period but child perimeters.
            if not child_perimeters_same_period_data.empty:
                return 'only-perimeters'

            # There is no data in child perimeters at all, aggregate by periods
            return 'only-periods'

        child_periods_same_perimeter_data = self.data.get_filtered_data_by_periods(
            filter_period_ids=all_children_period_ids,
            perimeter_id=perimeter_id,
            year=year,
            indicator_id=indicator_id
        )

        # There is data in the same Perimeter but child periods.
        if not child_periods_same_perimeter_data.empty:
            return 'only-periods'

        # There is no data in child periods at all, aggregate by perimeters
        return 'only-perimeters'


