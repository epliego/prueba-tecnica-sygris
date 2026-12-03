import pandas as pd # type: ignore
import numpy # type: ignore
import json
from typing import Union, List, Optional, Set, Dict, Any

from ...utils.logger import get_logger
from ..AggregationStrategy import AggregationStrategy


class AggregationUpPerimeters(AggregationStrategy):
    """
    Aggregation strategy to aggregate children values UP by perimeters tree.

    This class implements the `_aggregate_recursively` method to perform aggregation
    of children values UP by the perimeters tree.

    Inherits from:
        AggregationStrategy: Abstract base class for different aggregation strategies.
    """

    @staticmethod
    def AGG_TYPE() -> str:
        return "up-perimeters"

    def _aggregate_recursively(
        self,
        period_id: Union[int, str],
        perimeter_id: Union[int, str],
        year: Union[int, str],
        indicator_id: Union[int, str],
    ) -> Union[int, float, str, bool, None]:
        """
        Aggregates children values UP by perimeters (tree or tags mode).
        Tree's aggregates values recursively by the tree structure.
        Tag's aggregates all child values adding up only non-None values.

        Args:
            period_id (Union[int, str]): The ID of the period for aggregation.
            perimeter_id (Union[int, str]): The ID of the perimeter for aggregation.
            year (Union[int, str]): The year for aggregation.
            indicator_id (Union[int, str]): The ID of the indicator for aggregation.

        Returns:
            int | float | str | bool | None: The aggregated value, or None if not found.

        This method aggregates the values from children perimeters up the tree by summing
        their values until a valid value is found or the tree is exhausted.
        """

        if self.data.has_manual_value(period_id, perimeter_id, year, indicator_id):
            manual_value = self.data.get_manual_value(period_id, perimeter_id, year, indicator_id)

            if pd.isna(manual_value):
                return None

            return manual_value

        if not self.indicators.exist(indicator_id):
            return None

        children_perimeter_ids = self.perimeters.get_children_ids(
            perimeter_id=perimeter_id,
            indicator_id=indicator_id
        )

        if len(children_perimeter_ids) == 0:
            return None

        is_tree_mode: bool = self.perimeters.is_tree()

        # If the indicator is not calculated, sum the children values from data_df
        if not self.indicators.is_calculated(indicator_id):
            if is_tree_mode:
                any_child_data = self.__has_any_child_data(
                    period_id=period_id,
                    perimeter_id=perimeter_id,
                    year=year,
                    indicator_id=indicator_id
                )

                if not any_child_data:
                    return None

            return self.__aggregation_controller(
                period_id=period_id,
                children_perimeter_ids=children_perimeter_ids,
                year=year,
                filter_indicator_id=indicator_id,
            )

        # Is a calculated indicator
        related_indicators = self.indicators.get_related_indicator_ids(
            indicator_ref=indicator_id
        )
        non_calculated_values = dict()
        apply_zero_fill = self.indicators.use_formula_zero_fill(
            indicator_ref=indicator_id
        )
        do_not_zero_fill_when_all_childs_are_missing = (
            apply_zero_fill
            and self.indicators.use_do_not_zero_fill_when_all_childs_are_missing(
                indicator_ref=indicator_id
            )
        )
        number_of_zero_filled_childs = 0
        number_of_child_indicators = len(related_indicators)

        # Aggregate non calculated values based on all children perimeters
        for related_indicator_id in related_indicators:
            if self.indicators.is_calculated(related_indicator_id):
                continue

            if self.AGG_TYPE() == self.indicators.get_agg_type(
                indicator_ref=related_indicator_id,
                perimeter_id=perimeter_id,
                period_id=period_id,
                year=year
            ):
                if is_tree_mode:
                    any_child_data = self.__has_any_child_data(
                        period_id=period_id,
                        perimeter_id=perimeter_id,
                        year=year,
                        indicator_id=related_indicator_id
                    )

                    if not any_child_data:
                        non_calculated_values[related_indicator_id] = None
                    else :
                        non_calculated_values[related_indicator_id] = self.__aggregation_controller(
                            period_id=period_id,
                            children_perimeter_ids=children_perimeter_ids,
                            year=year,
                            filter_indicator_id=related_indicator_id,
                        )
                else:
                    non_calculated_values[related_indicator_id] = self.__aggregation_controller(
                        period_id=period_id,
                        children_perimeter_ids=children_perimeter_ids,
                        year=year,
                        filter_indicator_id=related_indicator_id,
                    )
            else:
                non_calculated_values[related_indicator_id] = (
                    self._aggregate_dependant_indicator(
                        period_id=period_id,
                        perimeter_id=perimeter_id,
                        year=year,
                        indicator_id=related_indicator_id,
                    )
                )

            if pd.isna(non_calculated_values[related_indicator_id]):
                if apply_zero_fill:
                    number_of_zero_filled_childs += 1

                    if (
                        do_not_zero_fill_when_all_childs_are_missing
                        and number_of_zero_filled_childs >= number_of_child_indicators
                    ):
                        if self.settings.get_verbose():
                            get_logger()(
                                f"AggregationUpPerimeters :: Missing ALL related indicator values "
                                f"calculating indicator {indicator_id}. "
                                f"The ZERO FILL is enabled BUT do_not_zero_fill_when_all_childs_are_missing "
                                f"option is configured, so skipping zero fill... "
                                f"Related_indicator_id: {related_indicator_id}, "
                                f"Perimeter_id: {perimeter_id}, "
                                f"Period_id: {period_id}, "
                                f"Year: {year}"
                            )

                        return None

                    if self.settings.get_verbose():
                        get_logger()(
                            f"AggregationUpPerimeters :: Missing related indicator value calculating indicator {indicator_id}. "
                            f"Applying ZERO FILL. "
                            f"Related_indicator_id: {related_indicator_id}, "
                            f"Perimeter_id: {perimeter_id}, "
                            f"Period_id: {period_id}, "
                            f"Year: {year}"
                        )

                    non_calculated_values[related_indicator_id] = 0
                else:
                    if self.settings.get_verbose():
                        get_logger()(
                            f"AggregationUpPerimeters :: Missing related indicator value calculating indicator {indicator_id}. "
                            f"EARLY RETURN -> None. "
                            f"Related_indicator_id: {related_indicator_id}, "
                            f"Perimeter_id: {perimeter_id}, "
                            f"Period_id: {period_id}, "
                            f"Year: {year}"
                        )

                    return None

        result = self.indicators.evaluate_formula(
            indicator_ref=indicator_id,
            values_dict=non_calculated_values
        )

        if pd.isna(result):
            return None

        return result

    def __aggregation_controller(
        self,
        period_id: Union[int, str],
        children_perimeter_ids: List[Union[str, int]],
        year: Union[int, str],
        filter_indicator_id: Union[int, str],
    ) -> Union[int, float, str, bool, None]:
        """
        Applies the configured aggregation for the requested indicator
        """

        is_default = self.indicators.use_sum_perimeters_aggregation(filter_indicator_id)
        is_avg = not is_default and self.indicators.use_avg_perimeters_aggregation(filter_indicator_id)

        if (is_default or is_avg):
            return self.__aggregate_sum_or_avg_childs(
                period_id=period_id,
                children_perimeter_ids=children_perimeter_ids,
                year=year,
                filter_indicator_id=filter_indicator_id,
                is_avg=is_avg
            )

        if self.indicators.use_weighted_avg_perimeters_aggregation(filter_indicator_id):
            return self.__weighted_avg_childs(
                period_id=period_id,
                children_perimeter_ids=children_perimeter_ids,
                year=year,
                filter_indicator_id=filter_indicator_id
            )

        if self.indicators.use_count_perimeters_aggregation(filter_indicator_id):
            return self.__count_values_childs(
                period_id=period_id,
                children_perimeter_ids=children_perimeter_ids,
                year=year,
                filter_indicator_id=filter_indicator_id
            )

        if self.indicators.use_maxlen_perimeters_aggregation(filter_indicator_id):
            return self.__maxlen_childs(
                period_id=period_id,
                children_perimeter_ids=children_perimeter_ids,
                year=year,
                filter_indicator_id=filter_indicator_id
            )

        if self.indicators.use_concat_perimeters_aggregation(filter_indicator_id):
            return self.__concat_childs(
                period_id=period_id,
                children_perimeter_ids=children_perimeter_ids,
                year=year,
                filter_indicator_id=filter_indicator_id
            )

        if self.indicators.use_bool_perimeters_aggregation(filter_indicator_id):
            return self.__bool_childs(
                period_id=period_id,
                children_perimeter_ids=children_perimeter_ids,
                year=year,
                filter_indicator_id=filter_indicator_id
            )

        agg_type = self.indicators.get_agg_perimeters_type(indicator_ref=filter_indicator_id)
        raise Exception(
            f"AggregationUpPerimeters :: Invalid indicator configuration. "
            f"The aggregation type for perimeters ({agg_type}) doesn't exists."
        )

    # Define a helper function to sum / avg childs recursively
    def __aggregate_sum_or_avg_childs(
        self,
        period_id: Union[int, str],
        children_perimeter_ids: List[Union[str, int]],
        year: Union[int, str],
        filter_indicator_id: Union[int, str],
        is_avg: bool
    ) -> Union[int, float, str, bool, None]:
        rows: Union[pd.DataFrame, pd.Series] = self.data.get_filtered_data_by_perimeters(
            period_id=period_id,
            filter_perimeter_ids=children_perimeter_ids,
            year=year,
            indicator_id=filter_indicator_id
        )

        value_field = self.data.get_settings().get_value_field()
        non_none_values = rows[rows[value_field].notna()]

        # Force the values to be treated as numeric during summation, ignoring any invalid
        # values or strings
        numeric_values = pd.to_numeric(non_none_values[value_field], errors='coerce')
        total_sum = numeric_values[~numpy.isnan(numeric_values)].sum() # type: ignore

        if self.perimeters.is_tree():
            # All child perimeter ids without value (or None)
            missing_perimeter_ids = self.__filter_mising_perimeter_ids(
                children_perimeter_ids,
                rows
            )

            # Recursively sum the values for the perimeters without a value (None)
            has_valid_childs = False
            for child_perimeter_id in missing_perimeter_ids:
                child_sum = self._aggregate_recursively(
                    period_id=period_id,
                    perimeter_id=child_perimeter_id,
                    year=year,
                    indicator_id=filter_indicator_id,
                )

                if pd.isna(child_sum):
                    continue

                has_valid_childs = True
                total_sum += child_sum

            if non_none_values.empty and not has_valid_childs:
                return None

            if is_avg:
                children_perimeter_ids_length = len(children_perimeter_ids)
                return total_sum / children_perimeter_ids_length

            return total_sum

        if self.perimeters.is_tags():
            # In tags mode, get_children gets all childrens of all "levels"
            # It does not require recursivity
            if non_none_values.empty:
                return None

            if is_avg:
                children_perimeter_ids_length = len(children_perimeter_ids)
                return total_sum / children_perimeter_ids_length

            return total_sum

        raise Exception(
            "AggregationUpPerimeters :: Invalid perimeters configuration, expected tags or tree type"
        )

    def __concat_childs(
        self,
        period_id: Union[int, str],
        children_perimeter_ids: List[Union[str, int]],
        year: Union[int, str],
        filter_indicator_id: Union[int, str],
    ) -> Optional[str]:
        rows: Union[pd.DataFrame, pd.Series] = self.data.get_filtered_data_by_perimeters(
            period_id=period_id,
            filter_perimeter_ids=children_perimeter_ids,
            year=year,
            indicator_id=filter_indicator_id
        )

        value_field = self.data.get_settings().get_value_field()
        non_none_values = rows[rows[value_field].notna()]
        values: List[str] = [str(v) for v in non_none_values[value_field] if pd.notna(v)]

        if self.perimeters.is_tree():
            # All child perimeter ids without value (or None)
            missing_perimeter_ids = self.__filter_mising_perimeter_ids(
                children_perimeter_ids,
                rows
            )

            extra_values: List[str] = []
            for child_perimeter_id in missing_perimeter_ids:
                child_value = self._aggregate_recursively(
                    period_id=period_id,
                    perimeter_id=child_perimeter_id,
                    year=year,
                    indicator_id=filter_indicator_id,
                )

                if pd.isna(child_value) or child_value is None or child_value == '':
                    continue

                extra_values.append(str(child_value))

            all_values = values + extra_values
            return " ".join(all_values) if all_values else None

        if self.perimeters.is_tags():
            concatenated = " ".join(values) if values else ""
            return concatenated or None

        raise Exception(
            "AggregationUpPerimeters :: Invalid perimeters configuration, expected tags or tree type"
        )

    def __count_values_childs(
        self,
        period_id: Union[int, str],
        children_perimeter_ids: List[Union[str, int]],
        year: Union[int, str],
        filter_indicator_id: Union[int, str],
    ) -> Optional[str]:
        rows: Union[pd.DataFrame, pd.Series] = self.data.get_filtered_data_by_perimeters(
            period_id=period_id,
            filter_perimeter_ids=children_perimeter_ids,
            year=year,
            indicator_id=filter_indicator_id
        )

        value_field = self.data.get_settings().get_value_field()
        non_none_values = rows[rows[value_field].notna()]
        value_counts: Dict[str, int] = (
           non_none_values[value_field]
            .map(self.__safe_str_value)
            .value_counts()
            .to_dict()
        )

        if self.perimeters.is_tree():
            missing_perimeter_ids = self.__filter_mising_perimeter_ids(
                children_perimeter_ids,
                rows
            )

            for child_perimeter_id in missing_perimeter_ids:
                child_result = self._aggregate_recursively(
                    period_id=period_id,
                    perimeter_id=child_perimeter_id,
                    year=year,
                    indicator_id=filter_indicator_id,
                )

                if not isinstance(child_result, str):
                    continue

                try:
                    parsed_dict = json.loads(child_result)

                    if not isinstance(parsed_dict, dict):
                        continue

                    for key, count in parsed_dict.items():
                        try:
                            value_counts[str(key)] = value_counts.get(str(key), 0) + int(count)
                        except (TypeError, ValueError):
                            continue
                except json.JSONDecodeError:
                    continue

        if not value_counts:
            return None

        return json.dumps(value_counts, ensure_ascii=False)

    def __maxlen_childs(
        self,
        period_id: Union[int, str],
        children_perimeter_ids: List[Union[str, int]],
        year: Union[int, str],
        filter_indicator_id: Union[int, str],
    ) -> Union[int, float, str, bool, None]:
        rows: Union[pd.DataFrame, pd.Series] = self.data.get_filtered_data_by_perimeters(
            period_id=period_id,
            filter_perimeter_ids=children_perimeter_ids,
            year=year,
            indicator_id=filter_indicator_id
        )

        value_field = self.data.get_settings().get_value_field()
        non_none_values = rows[rows[value_field].notna()]
        values: List[Union[int, float, str, bool]] = non_none_values[value_field].to_list()

        if self.perimeters.is_tree():
            missing_perimeter_ids = self.__filter_mising_perimeter_ids(
                children_perimeter_ids,
                rows
            )

            for child_perimeter_id in missing_perimeter_ids:
                child_value = self._aggregate_recursively(
                    period_id=period_id,
                    perimeter_id=child_perimeter_id,
                    year=year,
                    indicator_id=filter_indicator_id,
                )

                if pd.isna(child_value) or child_value is None or child_value == '':
                    continue

                values.append(child_value)

        if not values:
            return None

        # Count the appearances and stay with the latest fashion in case of a tie
        counts = {}
        for v in values:
            v_str = str(v)
            counts[v_str] = counts.get(v_str, 0) + 1

        # Reverse order of appearance to keep the last value in a tie
        max_count = max(counts.values())
        for v in reversed(values):
            v_str = str(v)

            if counts[v_str] == max_count:
                return v

        return None  # Fallback that should never be reached

    def __bool_childs(
        self,
        period_id: Union[int, str],
        children_perimeter_ids: List[Union[str, int]],
        year: Union[int, str],
        filter_indicator_id: Union[int, str],
    ) -> Optional[int]:
        """
        Aggregates childs using BOOL method.

        Returns:
            (None, tinyint): None if there is no child values at all, 1 if some child value is
                "truthy" and 0 otherwhise.
        """
        rows: Union[pd.DataFrame, pd.Series] = self.data.get_filtered_data_by_perimeters(
            period_id=period_id,
            filter_perimeter_ids=children_perimeter_ids,
            year=year,
            indicator_id=filter_indicator_id
        )

        value_field = self.data.get_settings().get_value_field()
        non_none_values = rows[rows[value_field].notna()]
        values = non_none_values[value_field].tolist()

        for v in values:
            if bool(v) and v != '0':
                return 1

        if self.perimeters.is_tree():
            found_valid_childs = False

            missing_perimeter_ids = self.__filter_mising_perimeter_ids(
                children_perimeter_ids,
                rows
            )

            if not missing_perimeter_ids and not values:
                return None

            for child_perimeter_id in missing_perimeter_ids:
                child_value = self._aggregate_recursively(
                    period_id=period_id,
                    perimeter_id=child_perimeter_id,
                    year=year,
                    indicator_id=filter_indicator_id,
                )

                # ignore None childs or empty childs
                if child_value is None or child_value == '':
                    continue

                found_valid_childs = True

                if bool(child_value) and child_value != '0':
                    return 1

            if found_valid_childs:
                return 0 # if tree mode, has valid childs, all are falsy

        if not values: # no valid child found
            return None

        return 0

    def __weighted_avg_childs(
        self,
        period_id: Union[int, str],
        children_perimeter_ids: List[Union[str, int]],
        year: Union[int, str],
        filter_indicator_id: Union[int, str]
    ) -> Optional[float]:
        normalizer_id = self.indicators.get_normalizer_id(filter_indicator_id)

        if normalizer_id is None:
            return None

        weighted_sum = 0
        total_weight = 0
        has_valid_values = False

        # Iterate over each child perimeter and aggregate values and weights
        for perimeter_id in children_perimeter_ids:
            value = self.data.get_value(
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=filter_indicator_id
            )
            weight = self.data.get_value(
                period_id=period_id,
                perimeter_id=perimeter_id,
                year=year,
                indicator_id=normalizer_id
            )

            # Try to aggregate the weight if it doesn't exist for this perimeter
            if pd.isna(weight):
                weight = self._aggregate_dependant_indicator(
                    period_id=period_id,
                    perimeter_id=perimeter_id,
                    year=year,
                    indicator_id=normalizer_id
                )

            # Aggregate the value if missing, and it's tree mode
            if pd.isna(value) and self.perimeters.is_tree():
                value = self._aggregate_recursively(
                    period_id=period_id,
                    perimeter_id=perimeter_id,
                    year=year,
                    indicator_id=filter_indicator_id
                )

            if pd.isna(value) or value == '' or pd.isna(weight) or weight == '':
                continue

            try:
                numeric_value = float(str(value))
                numeric_weight = float(str(weight))
            except (ValueError, TypeError):
                continue

            has_valid_values = True
            weighted_sum += numeric_value * numeric_weight
            total_weight += numeric_weight

        if not has_valid_values:
            return None

        if total_weight == 0 or weighted_sum == 0:
            return 0

        return weighted_sum / total_weight

    def __filter_mising_perimeter_ids(
        self,
        children_perimeter_ids: List[Union[str, int]],
        rows: Union[pd.DataFrame, pd.Series]
    ) -> Set[Union[str, int]]:
        # All child perimeter ids without value (or None)
        value_field = self.data.get_settings().get_value_field()
        none_values = rows[rows[value_field].isna()]
        perimeter_id_field = self.data.get_settings().get_perimeter_id_field()
        children_perimeter_ids_set = set(children_perimeter_ids)
        present_ids = set(rows[perimeter_id_field].unique())
        missing_ids = children_perimeter_ids_set - present_ids
        none_ids = set(none_values[perimeter_id_field].unique())

        return missing_ids | none_ids

    def __has_any_child_data(
        self,
        period_id: Union[int, str],
        perimeter_id: Union[int, str],
        year: Union[int, str],
        indicator_id: Union[int, str],
    ) -> bool:
        all_children_perimeter_ids = self.perimeters.get_all_children_ids(
            perimeter_id=perimeter_id,
            indicator_id=indicator_id
        )

        if len(all_children_perimeter_ids) == 0:
            return False

        filtered_rows = self.data.get_filtered_data_by_perimeters(
            period_id=period_id,
            filter_perimeter_ids=all_children_perimeter_ids,
            year=year,
            indicator_id=indicator_id
        )

        if filtered_rows.empty:
            return False

        return True

    @staticmethod
    def __safe_str_value(val: Any) -> str:
        if isinstance(val, float) and val.is_integer():
            return str(int(val))  # 1.0 → "1"
        return str(val)