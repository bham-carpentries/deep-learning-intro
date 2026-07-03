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
import jupytext
import re
import sys
from typing import NamedTuple


DIRECTIVE_MAP: dict[str, str] = {
    "questions": "{important icon=false} 💭 Questions",
    "objectives": "{important icon=false} 🔎 Objectives",
    "keypoints": "{important icon=false} 🔑 Key Points",
    "instructor": "{note .dropdown icon=false} ✍️ Instructor Note",
    "callout": "{attention icon=false} 🔔 Callout",
    "caution": "{danger icon=false} ⚠️ Caution",
    "prereq": "{note icon=false} ✅ Prerequisites",
    "checklist": "{note icon=false} 📝 Checklist",
    "challenge": "{tip icon=false} ⚡️ Challenge",
    "hint": "{hint .dropdown icon=false} 💡 Hint",
    "solution": "{hint .dropdown icon=false} Solution",
    "discussion": "{tip icon=false} 💬 Discussion",
    "testimonial": "{note icon=false} ❤️ Testimonial"
}


class FenceStartError(Exception):
    """Exception raised when a fence match is not a fence start."""


class FenceMatchError(Exception):
    """Exception raised when a fence match is not correct."""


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
    lines: list[str]
    level: Fence


class Fence:
    """Base class for fenced div elements.
    
    Attributes:
        directive (str): The MyST directive to convert to.
    """
    marker: str = ":"
    min_markers: int = 3

    def __init__(self, directive: str, level: int = 0, indent: int = 0):
        """Initialize a Fence with the given lines and marker.

        Args:
            directive (str): The MyST directive to convert to.
            level (int): The level of the fence, used to determine the number of colons to use for the fence.
            indent (int): The number of spaces to indent the div fences.
        """
        self.directive: str = directive
        self.level: int = level
        self.indent: int = indent  # number of spaces to indent the div fences

    def fencepost(self) -> str:
        return f"{' ' * self.indent}{self.marker * (self.min_markers + self.level)}"

    def start(self, post: str) -> str:
        return f"{post}{self.directive}"

    def from_carpentries(self, lines: list[str]) -> FencedDiv:
        """Wrap the lines as a fenced div from the Carpentries syntax

        Returns:
            FencedDiv: The lines converted to MyST syntax.
        """

        post = self.fencepost()
        result = [self.start(post)] + lines + [post]
        return FencedDiv(lines=result, level=self.level)


class TabFence(Fence):
    """A fenced div element that contains a set of tabbed elements.
    
    The Carpentries defines each tab in a tab block with a level-3 heading. These
    will need converting to MyST tab-item div elements in the following way:
    tab --> {tab-set}
    then all level-3 headings are converted to '{tab-item} Heading' where Heading is the
    text of the level-3 heading.

    The marker is used to fence the tab items and is increased by one colon for the
    outer tab set.
    """
    directive = "{tab-set}"

    def __init__(self, level: int = 0, indent: int = 0):
        """Initialize a TabFence with the given lines and marker.

        Args:
            level (int): The level of the tab fence, used to determine the number of colons to use for the fence.
            indent (int): The number of spaces to indent the div fences.
        """
        self.level: int = level
        self.indent: int = indent

    def tab_item_directive(self, heading: str) -> str:
        """Return the MyST tab-item directive with the given heading."""
        return f"{{tab-item}} {heading}"

    def item_from_carpentries(self, lines: list[str], i: int) -> tuple[list[str], int]:
        """Convert a level-3 heading block to a MyST tab-item block.

        Starting at index i (a '### heading' line), collects lines until the
        next heading or closing fence, then wraps them in a tab-item div.
        Returns (converted_lines, next_i) where next_i is the index of the
        next '### ' heading or the closing fence.

        Args:
            i (int): The index of the current line (a '### heading' line).

        Returns:
            tuple[list[str], int]: A tuple containing the converted lines and the index
                of the next '### ' heading or penultimate line (whichever comes first).
        """
        heading = lines[i].split(maxsplit=1)[1]
        post = self.fencepost()
        result = [f"{post}{self.tab_item_directive(heading)}"]
        i += 1
        while i < (len(lines) - 1) and not lines[i].lstrip().startswith("### "):
            result.append(lines[i])
            i += 1
        result.append(post)
        return result, i

    def from_carpentries(self, lines: list[str]) -> list[str]:
        """Convert lines to MyST syntax, handling nested tab items.
        
        Returns:
            list[str]: The lines converted to MyST syntax, with nested tab items
                converted to MyST tab-item divs.
        """
        result = []
        level = self.level + 1
        post = f"{' ' * self.indent}{self.marker * (self.min_markers + level)}"
        result.append(self.start(post))
        i = 0
        while i < len(lines):
            if lines[i].lstrip().startswith("### "):
                tab_result, i = self.item_from_carpentries(lines, i)
                result += tab_result
            else:
                result.append(lines[i])
                i += 1
        result.append(post)
        return FencedDiv(lines=result, level=level)


class GroupTabFence(TabFence):
    """A fenced div element that contains a set of tabbed elements with synchronized headings."""

    def tab_item_directive(self, heading: str) -> str:
        """Return the MyST tab-item directive with the given heading.

        The sync attribute is set to the heading converted to lowercase and with spaces
        replaced by hyphens.
        """
        # convert heading to lowercase and replace spaces with hyphens
        sync = heading.lower().replace(" ", "-")
        return f"{{tab-item sync={sync}}} {heading}"


class CodeFence(Fence):
    """A fenced div element that contains a code block.

    The MyST directive is '{code} language' where language is the language of the code
    block (e.g. 'python').
    """
    marker = "`"

    def __init__(self, language: str, level: int = 0, indent: int = 0):
        """Initialize a CodeFence with the given lines, marker, and language.

        Args:
            lines (list[str]): The lines comprising the fenced div element.
            marker (str): The marker used to fence the div element (e.g. '```').
            language (str): The language of the code block (e.g. 'python').
        """
        self.language = language
        super().__init__("{code}", level, indent)

    def start(self, post: str) -> str:
        """The start of the code fence."""
        return f"{post}{self.directive} {self.language}"


class DivConverter:
    marker_pattern: str = r"\s*(?::{3,}|`{3,})"
    directive_pattern: str = r".+"

    def __init__(self, lines: list[str], instructor: bool = False, language: str = "python"):
        self.lines = lines
        self.instructor = instructor
        self.language = language

    def make_fence(self, post: str, directive: str) -> Fence:
        """Return the appropriate Fence subclass for the given marker and directive.

        Args:
            post (str): The fencepost (e.g. ':::' or '```').
            directive (str): The directive.

        Returns:
            Fence: An instance of the appropriate Fence subclass for the given lines.

        Raises:
            FenceDirectiveError: If the directive is unknown.
        """
        level = len(post.strip()) - 3
        indent = len(post) - len(post.lstrip())

        if post.lstrip().startswith("```"):
            # Assume the language is the directive
            return CodeFence(directive, level=level, indent=indent)
        elif directive == "tab":
            return TabFence(level=level, indent=indent)
        elif directive == "group-tab":
            return GroupTabFence(level=level, indent=indent)    
        elif directive in DIRECTIVE_MAP:
            return Fence(directive=DIRECTIVE_MAP[directive], level=level, indent=indent)
        else:
            raise FenceDirectiveError(f"Unknown fenced div directive '{directive}'.")

    def convert(self) -> list[str]:
        """Convert all fenced div elements in lines to MyST syntax.

        Returns:
            list[str]: The lines converted to MyST syntax.
        """
        result, _ = self.convert_from(0)
        return result

    def convert_from(self, i: int, depth: int = 0, parent: Fence | None = None) -> tuple[list[str], int]:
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
                if depth == 0:
                    raise DivConversionError(f"Unexpected end fence '{line}'.", i)
                # Closing fence of the enclosing div - hand control back to caller
                return result, i

            start_match = re.match(rf"^({self.marker_pattern})\s*({self.directive_pattern})\s*$", line)
            if start_match is not None:
                post = start_match.group(1)
                directive = start_match.group(2)

                try:
                    fence = self.make_fence(post, directive)
                except FenceDirectiveError as e:
                    # Re-raise as DivConversionError with the line number of the start fence
                    raise DivConversionError(f"Failed to create fenced div from directive '{line}'.", i) from e

                inner, i = self.convert_from(i + 1, depth + 1, parent=fence)
                # j now points at the closing fence of this div

                i += 1  # Move past the closing fence for the next iteration

                if not self.instructor and directive == "instructor":
                    # Skip instructor notes if the flag is not set
                    continue

                if isinstance(fence, CodeFence) and depth == 0:
                    if fence.language == self.language:
                        # convert any top-level code block with the specified language to a code-cell
                        fence.directive = "{code-cell}"

                    if fence.language == "output":
                        continue  # skip output blocks entirely

                div = fence.from_carpentries(inner)

                if parent is not None and div.level >= parent.level:
                    parent.level = div.level + 1  # Ensure parent level is greater than child level

                result += div.lines
            else:
                result.append(line)
                i += 1
        return result, i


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
        "--instructor", "-i",
        action="store_true",
        help="Include instructor notes in the output.",
    )
    parser.add_argument(
        "--format", "-f",
        type=str,
        choices=["md", "ipynb"],
        default="md",
    )
    parser.add_argument(
        "--language", "-l",
        type=str,
        default="python",
        help="Language of top-level code blocks to convert to executable code-cells.",
    )
    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as file:
        lines = file.read().splitlines()

    converter = DivConverter(lines, instructor=args.instructor, language=args.language)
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
