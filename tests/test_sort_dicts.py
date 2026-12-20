from textwrap import dedent

import libcst as cst

from zsort.sort import sort_module


def sort_source(source: str) -> str:
    return sort_module(cst.parse_module(source)).code


def check(before: str, after: str | None = None) -> None:
    """after=None means the source must come back unchanged."""
    before = dedent(before)
    expected = before if after is None else dedent(after)
    assert sort_source(before) == expected


def test_unmarked_dict_untouched():
    check(
        """
        X = {
            "b": 1,
            "a": 2,
        }
        """
    )


def test_marker_must_be_on_brace_line():
    check(
        """
        # zsort
        X = {
            "b": 1,
            "a": 2,
        }
        """
    )


def test_basic_sort():
    check(
        """
        X = {  # zsort
            "b": 1,
            "a": 2,
        }
        """,
        """
        X = {  # zsort
            "a": 2,
            "b": 1,
        }
        """,
    )


def test_already_sorted_is_unchanged():
    check(
        """
        X = {  # zsort
            "a": 2,
            "b": 1,
        }
        """
    )


def test_single_line_layout():
    # The marker needs a newline after the brace, so single-line dicts can't opt in.
    check('X = {"b": 1, "a": 2}\n')


def test_trailing_comments_travel_with_entry():
    check(
        """
        X = {  # zsort
            "b": 1,  # about b
            "a": 2,  # about a
        }
        """,
        """
        X = {  # zsort
            "a": 2,  # about a
            "b": 1,  # about b
        }
        """,
    )


def test_leading_comment_lines_travel_with_entry():
    check(
        """
        X = {  # zsort
            # about b
            "b": 1,
            # about a
            "a": 2,
        }
        """,
        """
        X = {  # zsort
            # about a
            "a": 2,
            # about b
            "b": 1,
        }
        """,
    )


def test_dangling_comment_before_closing_brace_stays_last():
    check(
        """
        X = {  # zsort
            "b": 1,
            "a": 2,
            # end of dict
        }
        """,
        """
        X = {  # zsort
            "a": 2,
            "b": 1,
            # end of dict
        }
        """,
    )


def test_no_trailing_comma_style_preserved():
    check(
        """
        X = {  # zsort
            "b": 1,
            "a": 2
        }
        """,
        """
        X = {  # zsort
            "a": 2,
            "b": 1
        }
        """,
    )


def test_no_trailing_comma_with_trailing_comment_on_last():
    check(
        """
        X = {  # zsort
            "b": 1,  # about b
            "a": 2  # about a
        }
        """,
        """
        X = {  # zsort
            "a": 2,  # about a
            "b": 1  # about b
        }
        """,
    )


def test_stable_for_duplicate_keys():
    check(
        """
        X = {  # zsort
            "a": 2,
            "b": 0,
            "a": 1,
        }
        """,
        """
        X = {  # zsort
            "a": 2,
            "a": 1,
            "b": 0,
        }
        """,
    )


def test_sorts_by_source_text_for_every_key_kind():
    # Textual order: "10" < "2", and non-literal keys are fine too.
    check(
        """
        X = {  # zsort
            2: "y",
            10: "x",
            foo.BAR: "z",
        }
        """,
        """
        X = {  # zsort
            10: "x",
            2: "y",
            foo.BAR: "z",
        }
        """,
    )


def test_nested_dict_needs_its_own_marker():
    check(
        """
        X = {  # zsort
            "b": {
                "z": 1,
                "y": 2,
            },
            "a": 0,
        }
        """,
        """
        X = {  # zsort
            "a": 0,
            "b": {
                "z": 1,
                "y": 2,
            },
        }
        """,
    )


def test_nested_marked_dict_sorts_independently():
    check(
        """
        X = {  # zsort
            "b": {  # zsort
                "z": 1,
                "y": 2,
            },
            "a": 0,
        }
        """,
        """
        X = {  # zsort
            "a": 0,
            "b": {  # zsort
                "y": 2,
                "z": 1,
            },
        }
        """,
    )


def test_spread_is_placed_at_the_end():
    check(
        """
        X = {  # zsort
            **other,
            "b": 1,
        }
        """,
        """
        X = {  # zsort
            "b": 1,
            **other,
        }
        """,
    )


def test_spreads_are_sorted():
    check(
        """
        X = {  # zsort
            "z": 1,
            **b,
            **a,
        }
        """,
        """
        X = {  # zsort
            "z": 1,
            **a,
            **b,
        }
        """,
    )


def test_space_before_comma_preserved():
    # Preserving the spacing before the comma is more important than preserving if the dict has a trailing comma or not
    check(
        """
        X = {  # zsort
            "b": 1   ,
            "c": 0 ,
            "a": 2
        }
        """,
        """
        X = {  # zsort
            "a": 2,
            "b": 1   ,
            "c": 0 ,
        }
        """,
    )
