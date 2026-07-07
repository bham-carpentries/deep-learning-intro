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
import argparse
import re
import sys
from abc import ABC, abstractmethod
from typing import NamedTuple

import jupytext


class FenceDirectiveError(Exception):
    """Exception raised when a fence match directive is unknown."""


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


class FencedDiv(NamedTuple):
    """A fenced div element."""
    lines: list[str]
    level: int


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
        parts = [f"{{{" ".join([self.name] + self.options)}}}"]
        if self.text:
            parts.append(self.text)
        return " ".join(parts)

    def __call__(self, lines: list[str]) -> FencedDiv:
        """Wrap the lines as a fenced div.

        Returns:
            FencedDiv: The lines converted to MyST syntax.
        """
        markers = self.mark()
        result = [f"{markers}{self.direct()}"] + lines + [markers]
        return FencedDiv(lines=result, level=self.level)


class AdmonitionFence(Fence):
    """An admonition fence."""
    name: str = "admonition"

    def __init__(
        self,
        level: int = 0,
        indent: int = 0,
        title: str | None = None,
        show_icon: bool = False,
        dropdown: Dropdown | None = None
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
        sync: str | None = None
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

    def __init__(self, level: int = 0, indent: int = 0):
        """Initialize a TabFence with the given lines and marker.

        Args:
            level (int): The level of the tab fence, used to determine the number of
                markers to use for the fence.
            indent (int): The number of spaces to indent the div fences.
        """
        super().__init__(level=level, indent=indent)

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
        align: str | None = None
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
            options.append(f"alt=\"{alt}\"")
        if self.width is not None:
            options.append(f"width={self.width}")
        if self.align is not None:
            options.append(f"align={self.align}")
        return options

    @property
    def text(self) -> str | None:
        """The text which follows the main fence directive (i.e. the image path)."""
        return self.path


class DivConverter:
    """Convert fenced div elements in The Carpentries Markdown to MyST syntax."""
    min_markers: int = 3
    marker_pattern: str = r"\s*:{3,}"
    directive_pattern: str = r".+"
    admonition_map: dict[str, tuple[type[AdmonitionFence], dict]] = {
        "questions": (ImportantFence, {"title": "💭 Questions"}),
        "objectives": (ImportantFence, {"title": "🎯 Objectives"}),
        "keypoints": (ImportantFence, {"title": "🔑 Key Points"}),
        "instructor": (NoteFence, {"title": "✍️ Instructor Note", "dropdown": Dropdown()}),
        "callout": (AttentionFence, {"title": "🔔 Callout"}),
        "caution": (DangerFence, {"title": "⚠️ Caution"}),
        "prereq": (NoteFence, {"title": "✅ Prerequisites"}),
        "checklist": (NoteFence, {"title": "📝 Checklist"}),
        "challenge": (TipFence, {"title": "⚡️ Challenge"}),
        "hint": (HintFence, {"title": "Give me a hint", "dropdown": Dropdown()}),
        "solution": (HintFence, {"title": "Show me the solution", "dropdown": Dropdown()}),
        "discussion": (TipFence, {"title": "💬 Discussion"}),
        "testimonial": (NoteFence, {"title": "❤️ Testimonial"}),
    }

    def __init__(self, lines: list[str], instructor: bool = False, language: str = "python"):
        """Initialize a DivConverter with the given lines.

        Args:
            lines (list[str]): The lines comprising the fenced div elements.
            instructor (bool): Whether to include instructor notes in the output.
            language (str): The language of top-level code blocks to convert to executable
                code-cells.
        """
        self.lines: list[str] = lines
        self.instructor: bool = instructor
        self.language: str = language
        self.indices: list[int] = list(range(len(self.lines)))

    def preprocess(self) -> None:
        """Preprocess the lines (e.g. expand reference definitions)."""
        # --- Step 1: Collect all reference definitions ---
        # Matches: [ref-id]: url  or  [ref-id]: url "title"  or  [ref-id]: url 'title'
        def_pattern = re.compile(
            r'^\[([^\]]+)\]:\s+(\S+)(?:\s+(?:"([^"]*)"|\'([^\']*)\'))?'
        )
        # TODO: Refs could be its own class for clarity
        refs: dict[str, tuple[str, str | None, str | None]] = {}
        skip: set[int] = set()

        i = 0
        while i < len(self.lines):
            def_match = def_pattern.match(self.lines[i])
            if def_match:
                ref_id = def_match.group(1)
                url = def_match.group(2)
                title = def_match.group(3) or def_match.group(4)
                skip.add(i)  # Skip definition line
                i += 1
                options: str | None = None
                if i < len(self.lines) and self.lines[i].strip().startswith("{"):
                    # NOTE: This gets repeated in collect_image, could be optimized
                    options, k, _ = self.collect_bracketed("{", "}", i, 1)
                    # Add lines from i to k to skip - skips all definition lines
                    skip = skip.union(range(i, k + 1))
                refs[ref_id] = (url, title, options)
                continue
            i += 1

        # --- Step 2: Expand usages, drop definition lines ---
        # TODO: separate this out, perhaps to a different method or class
        ref_pattern = re.compile(r'\[([^\]]*)\](?:\[([^\]]*)\])?(?!\()')
        def replace_ref(m: re.Match) -> str:
            text = m.group(1)
            # group(2) is None for shortcut [text], "" for implicit [text][], or an explicit id
            ref_id = (m.group(2) or text).lower()
            ref = refs.get(ref_id)
            if ref is None:
                return m.group(0)  # unknown ref — leave unchanged

            # NOTE: MyST doesn't support titles in links, so we drop them here
            url, _, options = ref
            suffix = f"{{{options}}}" if options else ""
            return f"[{text}]({url}){suffix}"

        result = []
        indices = []
        for i, line in enumerate(self.lines):
            if i in skip:
                continue
            result.append(ref_pattern.sub(replace_ref, line))
            indices.append(self.indices[i])
        self.lines = result
        self.indices = indices

    def convert(self) -> list[str]:
        """Convert all fenced div elements in lines to MyST syntax.

        Returns:
            list[str]: The lines converted to MyST syntax.
        """
        result, _ = self.convert_from(0)
        return result

    def convert_from(
        self,
        i: int,
        depth: int = 0,
        parent: Fence | None = None
    ) -> tuple[list[str], int]:
        """Process lines from index i, returning (result, next_i, level).

        Stops and returns when a closing fence is encountered (so the caller
        can collect it as the closing line of its own div), or at end of input.

        Keeps track of the depth of nested divs.

        Raises:
            DivConversionError: If a div conversion fails, with the index of the line
                where the error occurred.
        """
        result = []

        while i < len(self.lines):
            line = self.lines[i]
            end_match = re.match(rf"^{self.marker_pattern}\s*$", line)

            if end_match is not None:
                # FIXME: A code block can start and end with ```.
                # More importantly, code blocks nest in a different way
                # with the inner blocks not being converted.
                if depth == 0:
                    raise DivConversionError(f"Unexpected end fence '{line}'.", self.indices[i])
                # Closing fence of the enclosing div - hand control back to caller
                return result, i

            start_match = re.match(rf"^({self.marker_pattern})\s*({self.directive_pattern})\s*$", line)

            if start_match is not None:
                markers = start_match.group(1)
                directive = start_match.group(2)

                fence = self.make_fence(markers, directive)
                if fence is None:
                    raise DivConversionError(
                        f"Failed to create fenced div from directive '{line}'.", self.indices[i]
                    )

                # Recursively convert lines until the closing fence of the current div is found
                inner, i = self.convert_from(i + 1, depth + 1, parent=fence)

                if isinstance(fence, TabFence):
                    # Convert tab items under set of tabs to MyST tab-item directives
                    grouped = directive == "group-tab"
                    inner = self.convert_tab_item_from(inner, fence, grouped=grouped)

                i += 1  # Move past the closing fence for the next iteration of the loop

                if not self.instructor and directive == "instructor":
                    # Skip instructor notes if the flag is not set
                    continue

                # Create the fenced div element
                div = fence(inner)

                if parent is not None and div.level >= parent.level:
                    # Ensure parent level is greater than child level
                    # FIXME: only matters if they share marker
                    parent.level = div.level + 1

                result += div.lines
                continue

            # Code
            code_match = re.match(r"^(\s*`{3,})(?:\s*(\S+))?\s*$", line)
            if code_match is not None:
                markers = code_match.group(1)
                language = code_match.group(2)
                level = len(markers.strip()) - self.min_markers  # infer level from number of markers above minimum
                indent = len(markers) - len(markers.lstrip())
                if language == self.language and depth == 0:
                    fence = CodeCellFence(level=level, indent=indent, language=language)
                else:
                    fence = CodeFence(level=level, indent=indent, language=language)
                inner = []
                end_pattern = re.compile(rf"^\s*{markers.strip()}\s*$")
                i += 1
                while i < len(self.lines):
                    line = self.lines[i]
                    end_match = end_pattern.match(line)
                    i += 1
                    if end_match is not None:
                        break
                    inner.append(line)
                if depth == 0 and fence.language == "output":
                    # Skip output blocks entirely
                    continue
                # Create the fenced div element
                div = fence(inner)
                result += div.lines
                continue

            # If the line matches image pattern, convert it to MyST image directive
            parts, i = self.collect_image(i)
            if parts is not None:
                level = 0
                if parent is not None:
                    level = parent.level - 1
                if level < 0:
                    level = 0
                    parent.level = 1
                # caption = image_match.group(1)
                # path = image_match.group(2)
                # remainder = image_match.group(3)
                caption, path, options = parts
                alt: str | None = None
                width: str | None = None
                align: str | None = None

                if options is not None:
                    alt = self.get_image_option("alt", options)
                    width = self.get_image_option("width", options)
                    align = self.get_image_option("align", options)

                # TODO: really it should be an ImageFence if caption is empty, otherwise a FigureFence
                figure_fence = FigureFence(path, level=level, alt=alt or caption, width=width, align=align)
                div = figure_fence([caption])
                result += div.lines
                i += 1
                # TODO: put all of this in another method
                continue

            result.append(line)
            i += 1

        return result, i

    def get_image_option(self, name: str, options: str) -> str | None:
        """Extract the value of an image option from the options string.

        Args:
            name (str): The name of the option to extract.
            options (str): The options string to search.
        """
        option_pattern = r"""(?:"([^"]*)"|'([^']*)'|([^\s}}]+))"""
        option_match = re.search(f"{re.escape(name)}={option_pattern}", options)
        if option_match is not None:
            # Return the first non-None group
            return next(group for group in option_match.groups() if group is not None)
        return None

    def collect_image(self, i: int):
        """Collect image directive from lines starting at index i if present."""
        bang_bracket = "!["
        first_line = self.lines[i]
        start_index = first_line.find(bang_bracket)
        if start_index == -1:
            return None, i

        caption, i, j = self.collect_bracketed("[", "]", i, start_index + len(bang_bracket))

        line = self.lines[i]
        if j >= len(line) or line[j] != "(":
            # NOTE: If the converter has not been preprocessed this could occur due to a reference link
            # We assume that the converter has been preprocessed and all reference links have been expanded
            raise DivConversionError(
                f"Expected '(' after closing bracket of image caption in line '{line}'.", self.indices[i]
            )

        path, i, j = self.collect_bracketed("(", ")", i, j + 1)

        # Assume there is no space between the closing parenthesis and the opening brace for options
        # Also, assume that the options are on the same line as the closeing parenthesis
        if j < len(line) and line[j] == "{":
            options, i, j = self.collect_bracketed("{", "}", i, j + 1)
        else:
            options = None
        # Any remaining characters get discarded

        return (caption, path, options), i

    def collect_bracketed(self, open_char: str, close_char: str, i: int, j: int):
        """Collect bracketed text from lines starting at index i and character index j."""
        chars: list[str] = []
        depth = 1
        while i < len(self.lines):
            line = self.lines[i]
            while j < len(line):
                char = line[j]
                if char == open_char:
                    depth += 1
                    chars.append(char)
                elif char == close_char:
                    depth -= 1
                    if depth == 0:
                        return "".join(chars), i, j + 1
                    chars.append(char)
                else:
                    chars.append(char)
                j += 1
            # Add space and move to next line
            chars.append(" ")
            i += 1
            j = 0
        raise DivConversionError(
            f"Unclosed '{open_char}': '{self.lines[i]}'.", self.indices[i]
        )

    def make_fence(self, markers: str, directive: str) -> Fence | None:
        """Return the appropriate Fence subclass for the given marker and directive.

        Args:
            markers (str): The Carpentries fence markers (e.g. ':::' or '```').
            directive (str): The Carpentries fence directive.
            depth (int): The depth of the fenced div element.

        Returns:
            Fence or None: An instance of the appropriate Fence subclass for the given lines.
        """
        level = len(markers.strip()) - self.min_markers  # infer level from number of markers above minimum
        indent = len(markers) - len(markers.lstrip())

        # Code elemnents
        # if markers.lstrip().startswith("```"):
        #     # Assume the language is the directive
        #     if directive == self.language and depth == 0:
        #         return CodeCellFence(level=level, indent=indent, language=directive)
        #     return CodeFence(level=level, indent=indent, language=directive)

        # Tabbed elements
        if directive in {"tab", "group-tab"}:
            return TabFence(level=level, indent=indent)

        # Admonition elements
        admonition = self.admonition_map.get(directive)
        if admonition is not None:
            return admonition[0](level=level, indent=indent, **admonition[1])

        return None

    def convert_tab_item_from(
        self,
        lines: list[str],
        parent: TabFence,
        grouped: bool = False
    ) -> list[str]:
        """Convert level-3 headings in lines to MyST tab-item directives.

        Args:
            lines (list[str]): The lines to convert.
            parent (TabFence): The parent tab fence.
            grouped (bool): Whether the tab items are grouped (i.e. have a sync attribute).

        Returns:
            list[str]: The lines converted to MyST syntax.
        """
        level_3_heading = "### "
        i = 0
        num_items = 0
        result = []

        while i < len(lines):
            if lines[i].lstrip().startswith(level_3_heading):
                # Convert to tab-item fence
                heading = lines[i].split(maxsplit=1)[1]
                sync = heading.lower().replace(" ", "-") if grouped else None
                fence = TabItemFence(
                    level=parent.level,
                    indent=parent.indent,
                    heading=heading,
                    sync=sync
                )

                # Collect all lines until the next level-3 heading or end of input
                inner = []
                i += 1
                while i < len(lines) and not lines[i].lstrip().startswith(level_3_heading):
                    inner.append(lines[i])
                    i += 1

                # Create the fenced div for the tab item and add it to the result
                div = fence(inner)
                result += div.lines
                num_items += 1
            else:
                result.append(lines[i])
                i += 1

        if num_items > 0:
            # Ensure that the parent tab set is fenced with one more marker than the tab items
            parent.level += 1

        return result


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
        "--output", "-o",
        type=str,
        help="Path to the output MyST file.",
    )
    parser.add_argument(
        "--instructor", "-I",
        action="store_true",
        help="Include instructor notes in the output.",
    )
    parser.add_argument(
        "--format", "-f",
        type=str,
        choices=["md", "ipynb"],
        # default="md",
    )
    parser.add_argument(
        "--language", "-L",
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
            print("Error: Could not determine output format from file extension. Please specify --format.")
            sys.exit(1)
    elif args.output is None:
        # Default to md if no output file is specified
        args.format = "md"

    with open(args.input, "r", encoding="utf-8") as file:
        lines = file.read().splitlines()

    converter = DivConverter(lines, instructor=args.instructor, language=args.language)
    converter.preprocess()  # TODO: catch exceptions here
    with open("debug.md", "w") as f:
        f.write("\n".join(converter.lines))
    try:
        result = converter.convert()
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
