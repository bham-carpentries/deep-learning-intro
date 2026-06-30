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
from abc import ABC
from typing import NamedTuple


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


class MystDiv(NamedTuple):
    lines: list[str]
    level: int


class FencedDiv(ABC):
    """Base class for fenced div elements.
    
    Attributes:
        directive (str): The MyST directive to convert to.
    """
    directive : str
    marker: str = ":"
    min_markers: int = 3

    def __init__(self, level: int = 0, indent: int = 0):
        """Initialize a FencedDiv with the given lines and marker.

        Args:
            lines (list[str]): The lines comprising the fenced div element.
            marker (str): The marker used to fence the div element (e.g. ':::').
        """
        self.level: int = level
        self.indent: int = indent  # number of spaces to indent the div fences

    def to_myst(self, lines: list[str]) -> MystDiv:
        """Wrap the lines in MyST syntax.

        Returns:
            MystDiv: The lines converted to MyST syntax.
        """

        fence = f"{' ' * self.indent}{self.marker * (self.min_markers + self.level)}"
        result = [f"{fence}{self.directive}"] + lines + [fence]
        return MystDiv(lines=result, level=self.level)


class QuestionsDiv(FencedDiv):
    directive = "{important icon=false} 💭 Questions"


class ObjectivesDiv(FencedDiv):
    directive = "{important icon=false} 🔎 Objectives"


class KeyPointsDiv(FencedDiv):
    directive = "{important icon=false} 🔑 Key Points"


class InstructorDiv(FencedDiv):
    directive = "{note .dropdown icon=false} ✍️ Instructor Note"


class CalloutDiv(FencedDiv):
    directive = "{attention icon=false} 🔔 Callout"


class CautionDiv(FencedDiv):
    directive = "{danger icon=false} ⚠️ Caution"


class PrereqDiv(FencedDiv):
    directive = "{note icon=false} ✅ Prerequisites"


class ChecklistDiv(FencedDiv):
    directive = "{note icon=false} 📝 Checklist"


class ChallengeDiv(FencedDiv):
    directive = "{tip icon=false} ⚡️ Challenge"


class HintDiv(FencedDiv):
    directive = "{hint .dropdown icon=false} 💡 Hint"


class SolutionDiv(FencedDiv):
    directive = "{hint .dropdown icon=false} Solution"


class DiscussionDiv(FencedDiv):
    directive = "{tip icon=false} 💬 Discussion"


class TestimonialDiv(FencedDiv):
    directive = "{note icon=false} ❤️ Testimonial"


class TabItemDev(FencedDiv):
    directive = "{tab-item}"


class TabDiv(FencedDiv):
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

    def tab_item_directive(self, heading: str) -> str:
        """Return the MyST tab-item directive with the given heading."""
        return f"{{tab-item}} {heading}"

    def item_to_myst(self, lines: list[str], i: int) -> tuple[list[str], int]:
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
        fence = f"{' ' * self.indent}{self.marker * (self.min_markers + self.level)}"
        result = [f"{fence}{self.tab_item_directive(heading)}"]
        i += 1
        while i < (len(lines) - 1) and not lines[i].lstrip().startswith("### "):
            result.append(lines[i])
            i += 1
        result.append(fence)
        return result, i

    def to_myst(self, lines: list[str]) -> list[str]:
        """Convert lines to MyST syntax, handling nested tab items.
        
        Returns:
            list[str]: The lines converted to MyST syntax, with nested tab items
                converted to MyST tab-item divs.
        """
        result = []
        level = self.level + 1
        fence = f"{' ' * self.indent}{self.marker * (self.min_markers + level)}"
        result.append(f"{fence}{self.directive}")
        i = 0
        while i < len(lines):
            if lines[i].lstrip().startswith("### "):
                tab_result, i = self.item_to_myst(lines, i)
                result += tab_result
            else:
                result.append(lines[i])
                i += 1
        result.append(fence)
        return MystDiv(lines=result, level=level)


class GroupTabDiv(TabDiv):
    """A fenced div element that contains a set of tabbed elements with synchronized headings."""

    def tab_item_directive(self, heading: str) -> str:
        """Return the MyST tab-item directive with the given heading.

        The sync attribute is set to the heading converted to lowercase and with spaces
        replaced by hyphens.
        """
        # convert heading to lowercase and replace spaces with hyphens
        sync = heading.lower().replace(" ", "-")
        return f"{{tab-item sync={sync}}} {heading}"


class CodeBlockDiv(FencedDiv):
    """A fenced div element that contains a code block.

    The MyST directive is '{code} language' where language is the language of the code
    block (e.g. 'python').
    """
    marker = "`"
    directive = "{code}"

    def __init__(self, language: str, level: int = 0, indent: int = 0):
        """Initialize a CodeBlockDiv with the given lines, marker, and language.

        Args:
            lines (list[str]): The lines comprising the fenced div element.
            marker (str): The marker used to fence the div element (e.g. '```').
            language (str): The language of the code block (e.g. 'python').
        """
        super().__init__(level, indent)
        self.language = language

    def to_myst(self, lines: list[str]) -> MystDiv:
        """Convert lines to MyST syntax, adding the language to the code directive."""
        fence = f"{' ' * self.indent}{self.marker * (self.min_markers + self.level)}"
        result = [f"{fence}{self.directive} {self.language}"] + lines + [fence]
        return MystDiv(lines=result, level=self.level)


def match_fence(
    line: str,
    marker_pattern: str = r"(\s*(?::{3,}|`{3,}))",
    directive_pattern: str | None = None
) -> re.Match | None:
    if directive_pattern is None:
        return re.match(rf"^{marker_pattern}\s*$", line)
    return re.match(rf"^{marker_pattern}\s*{directive_pattern}\s*$", line)


def make_div(start_match: re.Match) -> FencedDiv:
    """Return the appropriate FencedDiv subclass for the given lines.

    Args:
        lines (list[str]): The lines comprising the fenced div element.

    Returns:
        FencedDiv: An instance of the appropriate FencedDiv subclass for the given lines.

    Raises:
        FenceDirectiveError: If the directive is unknown.
    """
    marker = start_match.group(1)
    directive = start_match.group(2)
    level = len(marker.strip()) - 3
    indent = len(marker) - len(marker.lstrip())
    if directive == "questions":
        return QuestionsDiv(level=level, indent=indent)
    elif directive == "objectives":
        return ObjectivesDiv(level=level, indent=indent)
    elif directive == "keypoints":
        return KeyPointsDiv(level=level, indent=indent)
    elif directive == "instructor":
        return InstructorDiv(level=level, indent=indent)
    elif directive == "callout":
        return CalloutDiv(level=level, indent=indent)
    elif directive == "caution":
        return CautionDiv(level=level, indent=indent)
    elif directive == "prereq":
        return PrereqDiv(level=level, indent=indent)
    elif directive == "checklist":
        return ChecklistDiv(level=level, indent=indent)
    elif directive == "challenge":
        return ChallengeDiv(level=level, indent=indent)
    elif directive == "hint":
        return HintDiv(level=level, indent=indent)
    elif directive == "solution":
        return SolutionDiv(level=level, indent=indent)
    elif directive == "discussion":
        return DiscussionDiv(level=level, indent=indent)
    elif directive == "testimonial":
        return TestimonialDiv(level=level, indent=indent)
    elif directive == "tab":
        return TabDiv(level=level, indent=indent)
    elif directive == "group-tab":
        return GroupTabDiv(level=level, indent=indent)
    elif marker.lstrip().startswith("```"):
        return CodeBlockDiv(level=level, indent=indent, language=directive)
    else:
        raise FenceDirectiveError(f"Unknown fenced div directive.")


class DivConverter:
    def __init__(self, lines: list[str], instructor: bool = False, language: str = "python"):
        self.lines = lines
        self.instructor = instructor
        self.language = language

    def convert(self) -> list[str]:
        """Convert all fenced div elements in lines to MyST syntax.

        Returns:
            list[str]: The lines converted to MyST syntax.
        """
        result, _ = self.convert_from(0)
        return result

    def convert_from(self, i: int, depth: int = 0, parent: FencedDiv | None = None) -> tuple[list[str], int]:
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
            end_match = match_fence(line)
            if end_match is not None:
                if depth == 0:
                    raise DivConversionError(f"Unexpected end fence '{line}'.", i)
                # Closing fence of the enclosing div - hand control back to caller
                return result, i

            start_match = match_fence(line, directive_pattern=r"(.+)")
            if start_match is not None:
                try:
                    div = make_div(start_match)  # work out kind of fenced div.
                except FenceDirectiveError as e:
                    # Re-raise as DivConversionError with the line number of the start fence
                    raise DivConversionError(f"Failed to create fenced div from directive '{line}'.", i) from e

                inner, i = self.convert_from(i + 1, depth + 1, parent=div)
                # j now points at the closing fence of this div

                i += 1  # Move past the closing fence for the next iteration

                if not self.instructor and isinstance(div, InstructorDiv):
                    # Skip instructor notes if the flag is not set
                    continue

                if isinstance(div, CodeBlockDiv) and depth == 0:
                    if div.language == self.language:
                        # convert any top-level code block with the specified language to a code-cell
                        div.directive = "{code-cell}"

                    if div.language == "output":
                        continue  # skip output blocks entirely

                myst_div = div.to_myst(inner)

                if parent is not None and myst_div.level >= parent.level:
                    parent.level = myst_div.level + 1  # Ensure parent level is greater than child level

                result += myst_div.lines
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

    with open(args.input, "r") as file:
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
        with open(args.output, "w") as file:
            file.write(s)


if __name__ == "__main__":
    main()
