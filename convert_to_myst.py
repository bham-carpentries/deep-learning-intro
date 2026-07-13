"""
The following fenced div elements are converted to MyST syntax with the specified
roles and icons:

questions --> {important icon=false} 💭 Questions
objectives --> {important icon=false} 🔎 Objectives
keypoints --> {important icon=false} 🔑 Key Points
instructor --> {note .dropdown icon=false} ✍️ Instructor Note
callout --> {attention icon=false} 🔔 Callout
caution --> {danger icon=false} ⚠️ Caution
prereq --> {note icon=false} ✅ Prerequisites
checklist --> {note icon=false} 📝 Checklist
challenge --> {tip icon=false} ⚡️ Challenge
hint --> {hint .dropdown icon=false} 💡 Hint
solution --> {hint .dropdown icon=false} Solution
discussion --> {tip icon=false} 💬 Discussion
testimonial --> {note icon=false} ❤️ Testimonial

The following fenced div elements are converted to MyST syntax as sets of tabbed
elements. The Carpentries defines each tab in a tab block with a level-3 heading.
These will need converting to MyST tab-item div elements in the following way:

tab --> {tab-set}
then all level-3 headings are converted to {tab-item} Heading

group-tab --> {tab-set}
then all level-3 headings are converted to {tab-item sync=heading} Heading

Code blocks are assumed to be any block starting with at least 3 backticks. If the block
is a top-level code block (not nested inside a fenced div) and the language matches the
chosen language, it is converted to a MyST code-cell. All other code blocks are
converted to MyST code blocks.

Any top-level code block with the directive "output" are skipped entirely.
"""

from __future__ import annotations

import argparse
import re
import sys
from abc import ABC, abstractmethod
from typing import Callable, NamedTuple

import jupytext


class DivConversionError(Exception):
    """Exception raised when a div conversion fails.

    Attributes:
        index (int): The index of the line where the error occurred.
    """

    def __init__(self, msg: str, index: int):
        """Initialize a DivConversionError with the given message and index.

        Args:
            msg (str): The error message.
            index (int): The index of the line where the error occurred.
        """
        self.index = index
        super().__init__(msg)


class Dropdown(NamedTuple):
    """A dropdown element that can be used in an admonition."""

    is_open: bool = False


class Fence(ABC):
    """Base class for a MyST fence.

    Attributes:
        name (str): The name of the fenced div element.
        marker (str): The marker to use for the fence.
        min_markers (int): The minimum number of markers to use for the fence.
        level (int): The level of the fence, used to determine the number of markers to
            use for the fence.
        indent (int): The number of spaces to indent the div fences.
    """

    name: str
    marker: str = ":"
    min_markers: int = 3

    def __init__(self, level: int = 0, indent: int = 0):
        """Initialize a Fence with the given lines and marker.

        Args:
            level (int): The level of the fence, used to determine the number of markers
                to use for the fence.
            indent (int): The number of spaces to indent the fence.
        """
        if level < 0:
            raise ValueError("Level must be a non-negative integer.")
        self.level = level
        self.indent = indent

    @property
    @abstractmethod
    def options(self) -> list[str]:
        """A list of options for the fence directive."""

    @property
    @abstractmethod
    def text(self) -> str | None:
        """The text which follows the main fence directive."""

    def mark(self) -> str:
        """Return the fence markers."""
        return f"{' ' * self.indent}{self.marker * (self.min_markers + self.level)}"

    def direct(self) -> str:
        """Return the fence directive."""
        parts = [f"{{{' '.join([self.name] + self.options)}}}"]
        if self.text:
            parts.append(self.text)
        return " ".join(parts)

    def __call__(self, lines: list[str]) -> list[str]:
        """Wrap the lines as a fenced div.

        Returns:
            list[str]: The lines converted to MyST syntax.
        """
        markers = self.mark()
        result = [f"{markers}{self.direct()}"] + lines + [markers]
        return result


class AdmonitionFence(Fence):
    """An admonition fence."""

    name: str = "admonition"

    def __init__(
        self,
        level: int = 0,
        indent: int = 0,
        title: str | None = None,
        show_icon: bool = False,
        dropdown: Dropdown | None = None,
    ):
        """Initialize a Fence with the given lines and marker.

        Args:
            level (int): The level of the fence, used to determine the number of markers
                to use for the fence.
            indent (int): The number of spaces to indent the div fences.
        """
        super().__init__(level=level, indent=indent)
        self.title: str | None = title
        self.show_icon: bool = show_icon
        self.dropdown: Dropdown | None = dropdown

    @property
    def options(self) -> list[str]:
        """Return the options to use for the fenced div element."""
        options = [f"icon={str(self.show_icon).lower()}"]
        if self.dropdown is not None:
            is_open = str(self.dropdown.is_open).lower()
            options += [".dropdown", f"open={is_open}"]
        return options

    @property
    def text(self) -> str | None:
        """The text which follows the main fence directive (i.e. the admonition title)."""
        return self.title


class ImportantFence(AdmonitionFence):
    """An important admonition fence."""

    name = "important"


class NoteFence(AdmonitionFence):
    """A note admonition fence."""

    name = "note"


class AttentionFence(AdmonitionFence):
    """An attention admonition fence."""

    name = "attention"


class DangerFence(AdmonitionFence):
    """A danger admonition fence."""

    name = "danger"


class TipFence(AdmonitionFence):
    """A tip admonition fence."""

    name = "tip"


class HintFence(AdmonitionFence):
    """A hint admonition fence."""

    name = "hint"


class TabItemFence(Fence):
    """A tab item fence."""

    name = "tab-item"

    def __init__(
        self,
        level: int = 0,
        indent: int = 0,
        heading: str | None = None,
        sync: str | None = None,
    ):
        """Initialize a TabItemFence with the given lines and marker.

        Args:
            level (int): The level of the fence, used to determine the number of markers
                to use for the fence.
            indent (int): The number of spaces to indent the div fences.
            heading (str or None): The heading of the tab item.
            sync (str or None): The synchronization attribute for the tab item.
        """
        super().__init__(level=level, indent=indent)
        self.heading: str | None = heading
        self.sync: str | None = sync

    @property
    def options(self) -> list[str]:
        """List of options for the tab item fence."""
        options = []
        if self.sync is not None:
            options.append(f"sync={self.sync}")
        return options

    @property
    def text(self) -> str | None:
        """The text which follows the main fence directive (i.e. the tab item heading)."""
        return self.heading


class TabFence(Fence):
    """A tab set fence."""

    name = "tab-set"

    def __init__(self, level: int = 0, indent: int = 0, grouped: bool = False):
        """Initialize a TabFence with the given lines and marker.

        Args:
            level (int): The level of the tab fence, used to determine the number of
                markers to use for the fence.
            indent (int): The number of spaces to indent the div fences.
            grouped (bool): Whether the tab set is grouped.
        """
        super().__init__(level=level, indent=indent)
        self.grouped: bool = grouped

    @property
    def options(self) -> list[str]:
        """List of options for the tab set fence.

        Currently, there are no options for tab sets.
        """
        return []

    @property
    def text(self) -> str | None:
        """The text which follows the main fence directive.

        Currently, there is no textfor tab sets.
        """
        return None


class CodeFence(Fence):
    """A fenced div element that contains a code block.

    The MyST directive is '{code} language' where language is the language of the code
    block (e.g. 'python').
    """

    name: str = "code"
    marker: str = "`"

    def __init__(self, level: int = 0, indent: int = 0, language: str | None = None):
        """Initialize a CodeFence with the given lines, marker, and language.

        Args:
            lines (list[str]): The lines comprising the fenced div element.
            marker (str): The marker used to fence the div element (e.g. '```').
            language (str): The language of the code block (e.g. 'python').
        """
        super().__init__(level=level, indent=indent)
        self.language: str | None = language

    @property
    def options(self) -> list[str]:
        """List of options for the code fence. Currently, there are no options for code fences."""
        return []

    @property
    def text(self) -> str | None:
        """The text which follows the main fence directive (i.e. the code language)."""
        return self.language


class CodeCellFence(CodeFence):
    """A fenced div element that contains an executable code cell."""

    name = "code-cell"


class FigureFence(Fence):
    """A fenced div element that contains an image.

    The MyST directive is '{image} path' where path is the path to the image file.
    """

    name: str = "figure"

    def __init__(
        self,
        path: str,
        level: int = 0,
        indent: int = 0,
        alt: str | None = None,
        width: str | None = None,
        align: str | None = None,
    ):
        """Initialize a FigureFence with the given lines, marker, and path.

        Args:
            lines (list[str]): The lines comprising the fenced div element.
            marker (str): The marker used to fence the div element (e.g. ':::').
            path (str): The path to the image file.
        """
        super().__init__(level=level, indent=indent)
        self.path: str = path
        self.alt: str | None = alt
        self.width: str | None = width
        self.align: str | None = align

    @property
    def options(self) -> list[str]:
        """List of options for the image fence. Currently, there are no options for image fences."""
        options = []
        if self.alt is not None:
            alt = self.alt.replace('"', '\\"')  # Escape double quotes in alt text
            options.append(f'alt="{alt}"')
        if self.width is not None:
            options.append(f"width={self.width}")
        if self.align is not None:
            options.append(f"align={self.align}")
        return options

    @property
    def text(self) -> str | None:
        """The text which follows the main fence directive (i.e. the image path)."""
        return self.path


class ConversionContext(NamedTuple):
    """Div conversion context."""

    lines: list[str]
    indices: list[int]
    handlers: list[ElementHandler]
    depth: int = 0
    parent: Fence | None = None
    callback: Callable[[str], bool] | None = None

    def child(
        self, parent: Fence, callback: Callable[[str], bool] | None = None
    ) -> ConversionContext:
        """Return a new child ConversionContext for an element with the given parent."""
        return ConversionContext(
            lines=self.lines,
            indices=self.indices,
            handlers=self.handlers,
            depth=self.depth + 1,
            parent=parent,
            callback=callback,
        )


class ElementHandler(ABC):
    """Element handler."""

    @abstractmethod
    def convert(self, context: ConversionContext, i: int) -> tuple[list[str], int]:
        """Convert the element starting at index i in the given context.

        Returns:
            tuple[list[str], int]: The converted lines and the index of the next line to process.
        """


class MarkedElementInfo(NamedTuple):
    """Information about a marked element."""

    end_pattern: re.Pattern
    directive: str
    level: int
    indent: int


class MarkedElementHandler(ElementHandler):
    """Marked element handler."""

    _min_markers: int = 3

    def __init_subclass__(cls, marker: str, **kwargs):
        super().__init_subclass__(**kwargs)
        if len(marker) != 1:
            raise ValueError("Marker must be a single character.")
        cls._marker = marker
        cls._pattern = re.compile(
            rf"^(\s*{cls._marker}{{{cls._min_markers},}})\s*(.+)\s*$"
        )

    def match(self, context: ConversionContext, i: int) -> MarkedElementInfo | None:
        """Match the marked element starting at index i in the given context."""
        fence_match = self._pattern.match(context.lines[i])
        if fence_match is None:
            return None
        prefix, directive = fence_match.groups()
        # Infer level from number of markers above minimum
        markers = prefix.strip()
        num_markers = len(markers)
        level = num_markers - self._min_markers
        indent = len(prefix) - len(prefix.lstrip())
        end_pattern = re.compile(rf"^\s*(?:{self._marker}{{{num_markers},}})\s*$")
        return MarkedElementInfo(end_pattern, directive, level, indent)


class FencedDivHandler(MarkedElementHandler, marker=":"):
    """Fenced div handler (includes instructor options)."""

    admonition_map: dict[str, tuple[type[AdmonitionFence], dict]] = {
        "questions": (ImportantFence, {"title": "💭 Questions"}),
        "objectives": (ImportantFence, {"title": "🎯 Objectives"}),
        "keypoints": (ImportantFence, {"title": "🔑 Key Points"}),
        "instructor": (
            NoteFence,
            {"title": "✍️ Instructor Note", "dropdown": Dropdown()},
        ),
        "callout": (AttentionFence, {"title": "🔔 Callout"}),
        "caution": (DangerFence, {"title": "⚠️ Caution"}),
        "prereq": (NoteFence, {"title": "✅ Prerequisites"}),
        "checklist": (NoteFence, {"title": "📝 Checklist"}),
        "challenge": (TipFence, {"title": "⚡️ Challenge"}),
        "hint": (HintFence, {"title": "Give me a hint", "dropdown": Dropdown()}),
        "solution": (
            HintFence,
            {"title": "Show me the solution", "dropdown": Dropdown()},
        ),
        "discussion": (TipFence, {"title": "💬 Discussion"}),
        "testimonial": (NoteFence, {"title": "❤️ Testimonial"}),
    }

    def __init__(self, instructor: bool = False):
        self.instructor = instructor

    def convert(self, context: ConversionContext, i: int) -> tuple[list[str], int]:
        """Convert the fenced div element starting at index i in the given context.

        Returns:
            tuple[list[str] | None, int]: The converted lines and the index of the next line to process.
        """
        info = self.match(context, i)
        if info is None:
            return [], i

        fence = self.make_fence(info)
        if fence is None:
            return [], i

        def inner_callback(line: str) -> bool:
            return info.end_pattern.match(line) is not None

        inner, i = convert_from(context.child(fence, callback=inner_callback), i + 1)

        if not self.instructor and info.directive == "instructor":
            # Skip instructor notes if the flag is not set
            return [], i + 1

        if context.parent is not None and fence.level >= context.parent.level:
            context.parent.level = fence.level + 1

        return fence(inner), i + 1

    def make_fence(self, info: MarkedElementInfo) -> Fence | None:
        """Return the appropriate Fence subclass for the given marker and directive.

        Args:
            markers (str): The Carpentries fence markers (e.g. ':::').
            directive (str): The Carpentries fence directive.
        """
        # Tabbed elements
        if info.directive in {"tab", "group-tab"}:
            # Increment the level for tab set to ensure tab items are nested under the tab set
            return TabFence(
                level=info.level,
                indent=info.indent,
                grouped=info.directive == "group-tab",
            )

        # Admonition elements
        admonition = self.admonition_map.get(info.directive)
        if admonition is not None:
            return admonition[0](level=info.level, indent=info.indent, **admonition[1])

        return None


class TabItemHandler(ElementHandler):
    """Tab item handler."""

    def convert(
        self,
        context: ConversionContext,
        i: int,
    ) -> tuple[list[str], int]:
        """Convert level-3 headings in lines to MyST tab-item directives.

        Args:
            lines (list[str]): The lines to convert.
            parent (TabFence): The parent tab fence.
            grouped (bool): Whether the tab items are grouped (i.e. have a sync attribute).

        Returns:
            list[str]: The lines converted to MyST syntax.
        """
        if context.parent is None or not isinstance(context.parent, TabFence):
            # Only applies to lines under a tab fence (handled by FencedDivHandler)
            return [], i

        if not self.is_level_3_heading(context.lines[i]):
            return [], i

        heading = context.lines[i].split(maxsplit=1)[1]
        sync = heading.lower().replace(" ", "-") if context.parent.grouped else None

        fence = TabItemFence(
            level=max(0, context.parent.level - 1),
            indent=context.parent.indent,
            heading=heading,
            sync=sync,
        )

        def inner_callback(line: str) -> bool:
            return self.is_level_3_heading(line) or context.callback(line)

        inner_lines, i = convert_from(
            context.child(fence, callback=inner_callback), i + 1
        )

        # Callback exits when the next line is a level-3 heading so we need to append final line
        # inner_lines.append(context.lines[i])

        if context.parent.level <= fence.level:
            # Ensure parent level is greater than child level
            context.parent.level = fence.level + 1

        return fence(inner_lines), i

    def is_level_3_heading(self, line: str) -> bool:
        """Return True if the line is a level-3 heading."""
        return line.lstrip().startswith("### ")


class CodeBlockHandler(MarkedElementHandler, marker="`"):
    """Code block handler (includes language options)."""

    def __init__(self, language: str | None = None):
        self.language = language

    def convert(self, context: ConversionContext, i: int) -> tuple[list[str], int]:
        """Convert the code block starting at index i in the given context.

        Returns:
            tuple[list[str], int]: The converted lines and the index of the next line to process.
        """
        info = self.match(context, i)
        if info is None:
            return [], i

        if info.directive == self.language and context.depth == 0:
            fence = CodeCellFence(
                level=info.level, indent=info.indent, language=info.directive
            )
        else:
            fence = CodeFence(
                level=info.level, indent=info.indent, language=info.directive
            )

        inner = []

        i += 1
        while i < len(context.lines):
            line = context.lines[i]
            end_match = info.end_pattern.match(line)
            i += 1
            if end_match is not None:
                break
            inner.append(line)

        if context.depth == 0 and fence.language == "output":
            # Skip output blocks entirely at top-level
            return [], i

        return fence(inner), i


class ImageHandler(ElementHandler):
    """Image handler."""

    def convert(self, context: ConversionContext, i: int) -> tuple[list[str], int]:
        parts, i = self._collect_image(context, i)
        if parts is None:
            return [], i

        level = 0
        if context.parent is not None:
            level = max(0, context.parent.level - 1)

        caption, path, options = parts
        alt: str | None = None
        width: str | None = None
        align: str | None = None

        if options is not None:
            alt = self._get_image_option("alt", options)
            width = self._get_image_option("width", options)
            align = self._get_image_option("align", options)

        # TODO: really it should be an ImageFence if caption is empty, otherwise a FigureFence
        fence = FigureFence(
            path, level=level, alt=alt or caption, width=width, align=align
        )
        if context.parent is not None and fence.level >= context.parent.level:
            # Ensure parent level is greater than child level
            context.parent.level = fence.level + 1
        return fence([caption]), i + 1

    def _collect_image(self, context: ConversionContext, i: int):
        """Collect image directive from lines starting at index i if present."""
        bang_bracket = "!["
        first_line = context.lines[i]
        start_index = first_line.find(bang_bracket)
        if start_index == -1:
            return None, i

        caption, i, j = collect_bracketed(
            context.lines, "[", "]", i, start_index + len(bang_bracket)
        )

        line = context.lines[i]
        if j >= len(line) or line[j] != "(":
            # NOTE: If the converter has not been preprocessed this could occur due to a reference link
            # We assume that the converter has been preprocessed and all reference links have been expanded
            raise DivConversionError(
                f"Expected '(' after closing bracket of image caption in line '{line}'.",
                context.indices[i],
            )

        path, i, j = collect_bracketed(context.lines, "(", ")", i, j + 1)

        # Assume there is no space between the closing parenthesis and the opening brace for options
        # Also, assume that the options are on the same line as the closeing parenthesis
        if j < len(line) and line[j] == "{":
            options, i, j = collect_bracketed(context.lines, "{", "}", i, j + 1)
        else:
            options = None
        # Any remaining characters get discarded

        return (caption, path, options), i

    def _get_image_option(self, name: str, options: str) -> str | None:
        """Extract the value of an image option from the options string.

        Args:
            name (str): The name of the option to extract.
            options (str): The options string to search.
        """
        option_pattern = r"""(?:"([^"]*)"|'([^']*)'|([^\s}}]+))"""
        option_match = re.search(rf"{re.escape(name)}\s*=\s*{option_pattern}", options)
        if option_match is not None:
            # Return the first non-None group
            return next(group for group in option_match.groups() if group is not None)
        return None


class Preprocessor(ABC):
    """Preprocessor"""

    @abstractmethod
    def process(
        self, lines: list[str], indices: list[int]
    ) -> tuple[list[str], list[int]]:
        """Preprocess the lines and indices.

        Returns:
            tuple[list[str], list[int]]: The preprocessed lines and indices.
        """


class ReferenceExpander(Preprocessor):
    """Expand reference definitions in the lines."""

    def_pattern = re.compile(
        r'^\[([^\]]+)\]:\s+(\S+)(?:\s+(?:"([^"]*)"|\'([^\']*)\'))?'
    )
    ref_pattern = re.compile(r"\[([^\]]*)\](?:\[([^\]]*)\])?(?!\()")

    def __init__(self):
        self.refs: dict[str, tuple[str, str | None, str | None]] = {}
        self.skip: set[int] = set()

    def process(
        self, lines: list[str], indices: list[int]
    ) -> tuple[list[str], list[int]]:
        """Expand reference definitions in the lines.

        Returns:
            tuple[list[str], list[int]]: The preprocessed lines and indices.
        """
        # --- Step 1: Collect all reference definitions ---
        self.collect_definitions(lines)

        # --- Step 2: Expand usages, drop definition lines ---
        return self.expand_references(lines, indices)

    def collect_definitions(self, lines: list[str]):
        """Collect reference definitions from the lines."""
        # Matches: [ref-id]: url  or  [ref-id]: url "title"  or  [ref-id]: url 'title'
        refs: dict[str, tuple[str, str | None, str | None]] = {}
        skip: set[int] = set()

        i = 0
        while i < len(lines):
            def_match = self.def_pattern.match(lines[i])
            if def_match:
                ref_id = def_match.group(1)
                url = def_match.group(2)
                title = def_match.group(3) or def_match.group(4)
                skip.add(i)  # Skip definition line
                i += 1
                options: str | None = None
                if i < len(lines) and lines[i].strip().startswith("{"):
                    # NOTE: This gets repeated in collect_image, could be optimized
                    options, k, _ = collect_bracketed(lines, "{", "}", i, 1)
                    # Add lines from i to k to skip - skips all definition lines
                    skip = skip.union(range(i, k + 1))
                refs[ref_id] = (url, title, options)
                continue
            i += 1
        self.refs = refs
        self.skip = skip

    def expand_references(
        self, lines: list[str], indices: list[int]
    ) -> tuple[list[str], list[int]]:
        """Expand reference usages in the lines, dropping definition lines."""
        new_lines = []
        new_indices = []
        for i, line in enumerate(lines):
            if i in self.skip:
                continue
            new_lines.append(self.ref_pattern.sub(self.replace_ref, line))
            new_indices.append(indices[i])
        return new_lines, new_indices

    def replace_ref(self, m: re.Match) -> str:
        """Replace a reference to a definition with its expanded form."""
        text = m.group(1)
        # group(2) is None for shortcut [text], "" for implicit [text][], or an explicit id
        ref_id = (m.group(2) or text).lower()
        ref = self.refs.get(ref_id)
        if ref is None:
            return m.group(0)  # unknown ref — leave unchanged

        # NOTE: MyST doesn't support titles in links, so we drop them here
        url, _, options = ref
        suffix = f"{{{options}}}" if options else ""
        return f"[{text}]({url}){suffix}"


def convert(
    lines: list[str],
    handlers: list[ElementHandler],
    preprocessors: list[Preprocessor] | None = None,
) -> tuple[list[str], int]:
    """Convert the given lines using the given handlers and preprocessors."""
    preprocessors = preprocessors or []
    indices = list(range(len(lines)))
    for preprocessor in preprocessors:
        lines, indices = preprocessor.process(lines, indices)
    context = ConversionContext(
        lines=lines,
        indices=indices,
        handlers=handlers,
    )
    return convert_from(context, 0)


def convert_from(
    context: ConversionContext,
    i: int,
) -> tuple[list[str], int]:
    """Convert from index i in the given context."""
    result = []
    while i < len(context.lines):
        line = context.lines[i]
        if context.callback is not None and context.callback(line):
            # Hand back to caller
            return result, i
        for handler in context.handlers:
            lines, j = handler.convert(context, i)
            result += lines
            if j > i:
                i = j
                break
        else:
            # If loop is not broken, no handler matched
            result.append(line)
            i += 1
    # TODO: raise an error if there are unclosed fences
    return result, i


def collect_bracketed(
    lines: list[str], open_char: str, close_char: str, i: int, j: int
):
    """Collect bracketed text from lines starting at index i and character index j."""
    new_lines: list[str] = []
    depth = 1
    while i < len(lines):
        line = lines[i]
        new_line = ""
        while j < len(line):
            char = line[j]
            if char == open_char:
                depth += 1
                new_line += char
            elif char == close_char:
                depth -= 1
                if depth == 0:
                    new_lines.append(new_line.strip())
                    return " ".join(new_lines), i, j + 1
                new_line += char
            else:
                new_line += char
            j += 1
        new_lines.append(new_line.strip())
        i += 1
        j = 0
    return None


def main():
    """Main function to parse command-line arguments and convert a Markdown file to MyST syntax."""
    parser = argparse.ArgumentParser(
        description="Convert fenced div elements in a Markdown file to MyST syntax."
    )
    parser.add_argument(
        "input",
        type=str,
        help="Path to the input Markdown file.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Path to the output MyST file.",
    )
    parser.add_argument(
        "--instructor",
        "-I",
        action="store_true",
        help="Include instructor notes in the output.",
    )
    parser.add_argument(
        "--format",
        "-f",
        type=str,
        choices=["md", "ipynb"],
        # default="md",
    )
    parser.add_argument(
        "--language",
        "-L",
        type=str,
        default="python",
        help="Language of top-level code blocks to convert to executable code-cells.",
    )
    args = parser.parse_args()

    # Attempt to get format from output file extension
    if args.format is None and args.output is not None:
        if args.output.endswith(".md"):
            args.format = "md"
        elif args.output.endswith(".ipynb"):
            args.format = "ipynb"
        else:
            print(
                "Error: Could not determine output format from file extension. Please specify --format."
            )
            sys.exit(1)
    elif args.output is None:
        # Default to md if no output file is specified
        args.format = "md"

    with open(args.input, "r", encoding="utf-8") as file:
        lines = file.read().splitlines()

    preprocessors = [ReferenceExpander()]
    handlers = [
        FencedDivHandler(instructor=args.instructor),
        TabItemHandler(),
        CodeBlockHandler(language=args.language),
        ImageHandler(),
    ]
    try:
        result, _ = convert(lines, handlers=handlers, preprocessors=preprocessors)
    except DivConversionError as e:
        print(f"Error converting line {e.index + 1} of {args.input}: {e}")
        sys.exit(1)

    s = "\n".join(result) + "\n"

    if args.format.lower() == "ipynb":
        # Convert string to notebook and back to string
        nb = jupytext.reads(s, fmt="md:myst")
        s = jupytext.writes(nb, fmt="ipynb")

    if args.output is None:
        sys.stdout.write(s)
    else:
        with open(args.output, "w", encoding="utf-8") as file:
            file.write(s)


if __name__ == "__main__":
    main()
