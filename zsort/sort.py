import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import override

import libcst as cst
from libcst.metadata import MetadataWrapper

MARKER = re.compile(r"^#\s*zsort\s*$")

_EMPTY_MODULE = cst.Module([])


@dataclass(frozen=True)
class _Entry[T]:
    """A dict entry plus the trivia that is attached to it."""

    # Comments or blank lines directly above the entry
    leading_comment: Sequence[cst.EmptyLine]
    # The indentation whitespace before the element
    leading_indent: cst.SimpleWhitespace
    element: T
    pre_comma_whitespace: cst.BaseParenthesizableWhitespace | None
    trailing_comment: cst.TrailingWhitespace


def _has_marker(node: cst.Dict) -> bool:
    ws = node.lbrace.whitespace_after
    if not isinstance(ws, cst.ParenthesizedWhitespace):
        return False
    comment = ws.first_line.comment
    return comment is not None and MARKER.match(comment.value) is not None


def _sort_dict(node: cst.Dict) -> cst.Dict:
    # Comments and witespace are associated in an annoying way here.
    # Comments on separate lines end up attached to the preceding comma. For example:
    #
    #  {
    #    "a": 1,
    #    # B must be a power of 2
    #    "b": 4,
    #  }
    #
    # The comment will end up attached to the comma at the end of "a" instead of to before the "b" element
    #
    # Even more confusingly, a comment after the same line as the last element ends up associated with the closing brace. e.g.
    #
    #  {
    #    "a": 1,
    #    "b": 4, # B must be a power of 2
    #  }
    #
    # The comment ends up associating with the `}` and not with the comma like all the other same line comments do.
    #
    # So a bunch of this code is just trying to manage this weirdness.

    simple_elements = []
    spreads = []
    trailing_comma = False
    for i, el in enumerate(node.elements):
        if i == 0:
            assert isinstance(node.lbrace.whitespace_after, cst.ParenthesizedWhitespace)
            leading_comment = node.lbrace.whitespace_after.empty_lines
            leading_indent = node.lbrace.whitespace_after.last_line
        else:
            previous_comma = node.elements[i - 1].comma
            assert not isinstance(previous_comma, cst.MaybeSentinel)
            assert isinstance(
                previous_comma.whitespace_after, cst.ParenthesizedWhitespace
            )
            leading_comment = previous_comma.whitespace_after.empty_lines
            leading_indent = previous_comma.whitespace_after.last_line
        if i != len(node.elements) - 1:
            assert not isinstance(el.comma, cst.MaybeSentinel)
            assert isinstance(el.comma.whitespace_after, cst.ParenthesizedWhitespace)
            trailing_comment = el.comma.whitespace_after.first_line
        else:
            if not isinstance(el.comma, cst.MaybeSentinel):
                assert isinstance(el.comma.whitespace_after, cst.SimpleWhitespace)
                assert el.comma.whitespace_after.value == ""
                trailing_comma = True
            # For some reason the last trailing comment ends up on the whitespace owned by the closing brace
            assert isinstance(
                node.rbrace.whitespace_before, cst.ParenthesizedWhitespace
            )
            trailing_comment = node.rbrace.whitespace_before.first_line
        if isinstance(el.comma, cst.Comma) and not (
            isinstance(el.comma.whitespace_before, cst.SimpleWhitespace)
            and el.comma.whitespace_before.value == ""
        ):
            pre_comma_whitespace = el.comma.whitespace_before
        else:
            pre_comma_whitespace = None
        el = el.with_changes(comma=cst.MaybeSentinel.DEFAULT)
        if isinstance(el, cst.DictElement):
            simple_elements.append(
                _Entry(
                    leading_comment,
                    leading_indent,
                    el,
                    pre_comma_whitespace,
                    trailing_comment,
                )
            )
        else:
            assert isinstance(el, cst.StarredDictElement)
            spreads.append(
                _Entry(
                    leading_comment,
                    leading_indent,
                    el,
                    pre_comma_whitespace,
                    trailing_comment,
                )
            )

    simple_elements = sorted(
        simple_elements,
        # To render the key for sorting, we need to use a dummy module
        key=lambda u: _EMPTY_MODULE.code_for_node(u.element.key).strip(),
    )

    spreads = sorted(
        spreads, key=lambda u: _EMPTY_MODULE.code_for_node(u.element).strip()
    )

    top_whitespace = node.lbrace.whitespace_after.with_changes(
        empty_lines=simple_elements[0].leading_comment,
        last_line=simple_elements[0].leading_indent,
    )

    new_elements: list[cst.BaseDictElement] = []
    for j, entry in enumerate(simple_elements):
        if j < len(simple_elements) - 1:
            if entry.pre_comma_whitespace is None:
                pre_whitespace = cst.SimpleWhitespace("")
            else:
                pre_whitespace = entry.pre_comma_whitespace
            whitespace_after = cst.ParenthesizedWhitespace(
                first_line=entry.trailing_comment,
                empty_lines=simple_elements[j + 1].leading_comment,
                last_line=simple_elements[j + 1].leading_indent,
            )
            new_comma = cst.Comma(pre_whitespace, whitespace_after)
        elif len(spreads) > 0:
            if entry.pre_comma_whitespace is None:
                pre_whitespace = cst.SimpleWhitespace("")
            else:
                pre_whitespace = entry.pre_comma_whitespace
            whitespace_after = cst.ParenthesizedWhitespace(
                first_line=entry.trailing_comment,
                empty_lines=spreads[0].leading_comment,
                last_line=spreads[0].leading_indent,
            )
            new_comma = cst.Comma(pre_whitespace, whitespace_after)
        else:
            if entry.pre_comma_whitespace is not None:
                new_comma = cst.Comma(
                    entry.pre_comma_whitespace, cst.SimpleWhitespace("")
                )
            elif trailing_comma:
                new_comma = cst.Comma(
                    cst.SimpleWhitespace(""), cst.SimpleWhitespace("")
                )
            else:
                new_comma = cst.MaybeSentinel.DEFAULT
        element = entry.element.with_changes(comma=new_comma)
        new_elements.append(element)

    for j, entry in enumerate(spreads):
        if j < len(spreads) - 1:
            if entry.pre_comma_whitespace is None:
                pre_whitespace = cst.SimpleWhitespace("")
            else:
                pre_whitespace = entry.pre_comma_whitespace
            whitespace_after = cst.ParenthesizedWhitespace(
                first_line=entry.trailing_comment,
                empty_lines=spreads[j + 1].leading_comment,
                last_line=spreads[j + 1].leading_indent,
            )
            new_comma = cst.Comma(pre_whitespace, whitespace_after)
        else:
            if entry.pre_comma_whitespace is not None:
                new_comma = cst.Comma(
                    entry.pre_comma_whitespace, cst.SimpleWhitespace("")
                )
            elif trailing_comma:
                new_comma = cst.Comma(
                    cst.SimpleWhitespace(""), cst.SimpleWhitespace("")
                )
            else:
                new_comma = cst.MaybeSentinel.DEFAULT
        element = entry.element.with_changes(comma=new_comma)
        new_elements.append(element)

    if len(spreads) == 0:
        bottom_whitespace = node.rbrace.whitespace_before.with_changes(
            first_line=simple_elements[-1].trailing_comment
        )
    else:
        bottom_whitespace = node.rbrace.whitespace_before.with_changes(
            first_line=spreads[-1].trailing_comment
        )

    return node.with_changes(
        lbrace=node.lbrace.with_changes(whitespace_after=top_whitespace),
        elements=new_elements,
        rbrace=node.rbrace.with_changes(whitespace_before=bottom_whitespace),
    )


class _ZSorter(cst.CSTTransformer):
    @override
    def leave_Dict(self, original_node: cst.Dict, updated_node: cst.Dict) -> cst.Dict:
        if not _has_marker(updated_node):
            return updated_node

        return _sort_dict(updated_node)


def sort_module(module: cst.Module) -> cst.Module:
    return MetadataWrapper(module).visit(_ZSorter())
