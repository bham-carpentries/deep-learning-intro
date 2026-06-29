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


class FenceStartError(Exception):
    """Exception raised when a fence match is not a fence start."""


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


class FencedDiv(ABC):
    """Base class for fenced div elements.
    
    Attributes:
        directive (str): The directive of the fenced div element.
        myst_directive (str): The MyST directive to convert to.
    """
    directive : str
    myst_directive : str

    def __init__(self, lines: list[str], marker: str):
        """Initialize a FencedDiv with the given lines and marker.
        
        Args:
            lines (list[str]): The lines comprising the fenced div element.
            marker (str): The marker used to fence the div element (e.g. ':::').
        """
        self.lines: list[str] = lines
        self.marker: str = marker

    def to_myst(self) -> list[str]:
        """Convert lines to MyST syntax.

        Returns:
            list[str]: The lines converted to MyST syntax.
        """
        result = [line for line in self.lines]
        result[0] = f"{self.marker}{self.myst_directive}"
        return result


class QuestionsDiv(FencedDiv):
    directive = "questions"
    myst_directive = "{important icon=false} 💭 Questions"


class ObjectivesDiv(FencedDiv):
    directive = "objectives"
    myst_directive = "{important icon=false} 🔎 Objectives"


class KeyPointsDiv(FencedDiv):
    directive = "keypoints"
    myst_directive = "{important icon=false} 🔑 Key Points"


class InstructorDiv(FencedDiv):
    directive = "instructor"
    myst_directive = "{note .dropdown icon=false} ✍️ Instructor Note"


class CalloutDiv(FencedDiv):
    directive = "callout"
    myst_directive = "{attention icon=false} 🔔 Callout"


class CautionDiv(FencedDiv):
    directive = "caution"
    myst_directive = "{danger icon=false} ⚠️ Caution"


class PrereqDiv(FencedDiv):
    directive = "prereq"
    myst_directive = "{note icon=false} ✅ Prerequisites"


class ChecklistDiv(FencedDiv):
    directive = "checklist"
    myst_directive = "{note icon=false} 📝 Checklist"


class ChallengeDiv(FencedDiv):
    directive = "challenge"
    myst_directive = "{tip icon=false} ⚡️ Challenge"


class HintDiv(FencedDiv):
    directive = "hint"
    myst_directive = "{hint .dropdown icon=false} 💡 Hint"


class SolutionDiv(FencedDiv):
    directive = "solution"
    myst_directive = "{hint .dropdown icon=false} Solution"


class DiscussionDiv(FencedDiv):
    directive = "discussion"
    myst_directive = "{tip icon=false} 💬 Discussion"


class TestimonialDiv(FencedDiv):
    directive = "testimonial"
    myst_directive = "{note icon=false} ❤️ Testimonial"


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
    directive = "tab"
    myst_directive = "{tab-set}"

    def tab_item_directive(self, heading: str) -> str:
        """Return the MyST tab-item directive with the given heading."""
        return f"{{tab-item}} {heading}"

    def item_to_myst(self, i: int) -> tuple[list[str], int]:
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
        heading = self.lines[i].split(maxsplit=1)[1]
        result = [f"{self.marker}{self.tab_item_directive(heading)}"]
        i += 1
        while i < (len(self.lines) - 1) and not self.lines[i].startswith("### "):
            result.append(self.lines[i])
            i += 1
        result.append(self.marker)
        return result, i

    def to_myst(self) -> list[str]:
        """Convert lines to MyST syntax, handling nested tab items.
        
        Returns:
            list[str]: The lines converted to MyST syntax, with nested tab items
                converted to MyST tab-item divs.
        """
        result = []
        marker = f"{self.marker}:"  # add colon after marker to allow nested fenced div
        result.append(f"{marker}{self.myst_directive}")
        i = 1
        while i < len(self.lines) - 1:
            if self.lines[i].startswith("### "):
                tab_result, i = self.item_to_myst(i)
                result += tab_result
            else:
                result.append(self.lines[i])
                i += 1
        result.append(f"{marker}")
        return result


class GroupTabDiv(TabDiv):
    """A fenced div element that contains a set of tabbed elements with synchronized headings."""
    directive = "group-tab"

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
    block (e.g. 'python'). The language is inferred from the `directive` argument passed
    to the constructor.
    """
    myst_directive = "{code}"

    def __init__(self, lines: list[str], marker: str, directive: str):
        """Initialize a CodeBlockDiv with the given lines, marker, and directive.
        
        Args:
            lines (list[str]): The lines comprising the fenced div element.
            marker (str): The marker used to fence the div element (e.g. '```').
            directive (str): The language of the code block (e.g. 'python').
        """
        self.directive = directive
        super().__init__(lines, marker)

    def to_myst(self) -> list[str]:
        """Convert lines to MyST syntax, adding the language to the code directive."""
        result = self.lines.copy()
        result[0] = f"{self.marker}{self.myst_directive} {self.directive}"
        return result


class FenceMatch:
    """Match the fence of a fenced div element.

    Attributes:
        directive_pattern (str): The regex pattern to match the directive of the fenced div.
        marker_pattern (str): The regex pattern to match the marker of the fenced div.
    """
    directive_pattern: str = r"(.+)"  # match any characters except trailing whitespace (greedy)
    marker_pattern: str = r"(\s*(?::{3,}|`{3,}))"  # match at least 3 colons or at least 3 backticks, with optional leading whitespace 

    def __init__(self, line: str):
        """Initialize a FenceMatch with the given line.

        Args:
            line (str): The line to match against the fence patterns.
        """
        self._line: str = line
        self._end: re.Match | None = re.match(rf"^{self.marker_pattern}\s*$", self._line)

        # Line cannot be both a start and end fence so only check for start if end is None
        start = None
        if self._end is None:
            start: re.Match | None = re.match(rf"^{self.marker_pattern}\s*{self.directive_pattern}\s*$", self._line)
        self._start: re.Match | None = start

    @property
    def line(self) -> str:
        """The line being matched."""
        return self._line

    def is_start(self) -> bool:
        """Return True if the line is the start of a fenced div, False otherwise."""
        return self._start is not None

    def is_end(self) -> bool:
        """Return True if the line is the end of a fenced div, False otherwise."""
        return self._end is not None

    def fenced_div(self, lines: list[str]) -> FencedDiv:
        """Return the appropriate FencedDiv subclass for the given lines.

        Args:
            lines (list[str]): The lines comprising the fenced div element.

        Returns:
            FencedDiv: An instance of the appropriate FencedDiv subclass for the given lines.

        Raises:
            FenceStartError: If the line is not the start of a fenced div
            FenceDirectiveError: If the directive is unknown.
        """
        if not self.is_start():
            raise FenceStartError(f"Line is not the start of a fenced div: '{self._line}'.")

        marker = self._start.group(1)
        directive = self._start.group(2)

        if directive == QuestionsDiv.directive:
            return QuestionsDiv(lines, marker)
        elif directive == ObjectivesDiv.directive:
            return ObjectivesDiv(lines, marker)
        elif directive == KeyPointsDiv.directive:
            return KeyPointsDiv(lines, marker)
        elif directive == InstructorDiv.directive:
            return InstructorDiv(lines, marker)
        elif directive == CalloutDiv.directive:
            return CalloutDiv(lines, marker)
        elif directive == CautionDiv.directive:
            return CautionDiv(lines, marker)
        elif directive == PrereqDiv.directive:
            return PrereqDiv(lines, marker)
        elif directive == ChecklistDiv.directive:
            return ChecklistDiv(lines, marker)
        elif directive == ChallengeDiv.directive:
            return ChallengeDiv(lines, marker)
        elif directive == HintDiv.directive:
            return HintDiv(lines, marker)
        elif directive == SolutionDiv.directive:
            return SolutionDiv(lines, marker)
        elif directive == DiscussionDiv.directive:
            return DiscussionDiv(lines, marker)
        elif directive == TestimonialDiv.directive:
            return TestimonialDiv(lines, marker)
        elif directive == TabDiv.directive:
            return TabDiv(lines, marker)
        elif directive == GroupTabDiv.directive:
            return GroupTabDiv(lines, marker)
        elif marker.strip().startswith("```"):
            return CodeBlockDiv(lines, marker, directive)
        else:
            raise FenceDirectiveError(f"Unknown fenced div directive: '{self._line}'.")


def convert_fenced_divs(lines: list[str], instructor: bool = False, language: str = "python") -> list[str]:
    """Recursively convert all fenced div elements in lines to MyST syntax.

    Handles nested divs (e.g. a solution block inside a challenge block) by
    converting the innermost div first, then working outwards.

    Args:
        lines (list[str]): The lines of the Markdown file to convert.
        instructor (bool): Whether to include instructor notes in the output.
        language (str): The language of top-level code blocks to convert to executable code-cells

    Returns:
        list[str]: The lines converted to MyST syntax.
    """

    def convert_from(i: int, depth: int = 0) -> tuple[list[str], int]:
        """Process lines from index i, returning (result, next_i).

        Stops and returns when a closing fence is encountered (so the caller
        can collect it as the closing line of its own div), or at end of input.

        Keeps track of the depth of nested divs.

        Raises:
            DivConversionError: If a div conversion fails, with the index of the line
                where the error occurred.
        """
        result = []
        while i < len(lines):
            fence_match = FenceMatch(lines[i])

            if fence_match.is_end():
                # Closing fence of the enclosing div - hand control back to caller
                if depth == 0:
                    raise DivConversionError(f"Unexpected end fence '{fence_match.line}'.", i)
                return result, i
            elif fence_match.is_start():
                j = i + 1

                # Recursively convert the body (inner divs are converted first)
                inner, j = convert_from(j, depth + 1)

                # j now points at the closing fence of this div
                close = lines[j]

                # Assemble and convert this div with its already-converted body
                div_lines = [fence_match.line] + inner + [close]
                try:
                    div = fence_match.fenced_div(div_lines)
                except FenceDirectiveError as e:
                    # Re-raise as DivConversionError with the line number of the start fence
                    raise DivConversionError("Failed to create fenced div from match.", i) from e

                if not instructor and isinstance(div, InstructorDiv):
                    # Skip instructor notes if the flag is not set
                    continue

                if isinstance(div, CodeBlockDiv) and depth == 0:
                    if div.directive == language:
                        # convert any top-level code block with the specified language to a code-cell
                        div.myst_directive = "{code-cell}"

                    if div.directive == "output":
                        continue  # skip output blocks entirely

                result += div.to_myst()
                i = j + 1
            else:
                result.append(fence_match.line)
                i += 1
        return result, i

    result, _ = convert_from(0)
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

    try:
        result = convert_fenced_divs(
            lines,
            instructor=args.instructor,
            language=args.language
        )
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
