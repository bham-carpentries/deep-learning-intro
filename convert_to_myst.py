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


def match_fence(
    line: str,
    marker_pattern: str = r"(\s*(?::{3,}|`{3,}))",
    directive_pattern: str | None = None
) -> re.Match | None:
    if directive_pattern is None:
        return re.match(rf"^{marker_pattern}\s*$", line)
    return re.match(rf"^{marker_pattern}\s*{directive_pattern}\s*$", line)

# start_match = match_fence(self.lines[0], directive_pattern=self.directive)
# if start_match is None:
#     raise FenceMatchError(f"Line '{self.lines[0]}' is not a valid start fence for directive '{self.directive}'.")

# end_match = match_fence(self.lines[-1])
# if end_match is None:
#     raise FenceMatchError(f"Line '{self.lines[-1]}' is not a valid end fence.")

class FencedDiv(ABC):
    """Base class for fenced div elements.
    
    Attributes:
        myst_directive (str): The MyST directive to convert to.
    """
    directive: str
    myst_directive : str

    def __init__(self, lines: list[str], start_marker: str, end_marker: str | None = None):
        """Initialize a FencedDiv with the given lines and marker.

        Args:
            lines (list[str]): The lines comprising the fenced div element.
            marker (str): The marker used to fence the div element (e.g. ':::').
        """
        self.lines: list[str] = lines
        self.start_marker: str = start_marker
        self.end_marker: str = end_marker if end_marker is not None else start_marker

        start_size = len(self.start_marker.strip())
        end_size = len(self.end_marker.strip())
        if start_size > end_size:
            raise ValueError(f"Start marker is longer than end marker: '{start_size}' vs '{end_size}'.")

    def to_myst(self) -> list[str]:
        """Convert lines to MyST syntax.

        Returns:
            list[str]: The lines converted to MyST syntax.
        """
        result = [f"{self.start_marker}{self.myst_directive}"] + self.lines + [self.end_marker]
        return result


class QuestionsDiv(FencedDiv):
    directive = "questions"
    myst_directive = "{important icon=false} 💭 Questions"


class ObjectivesDiv(FencedDiv):
    directive = "objectives"
    myst_directive = "{important icon=false} 🔎 Objectives"


class KeyPointsDiv(FencedDiv):
    myst_directive = "{important icon=false} 🔑 Key Points"


class InstructorDiv(FencedDiv):
    myst_directive = "{note .dropdown icon=false} ✍️ Instructor Note"


class CalloutDiv(FencedDiv):
    myst_directive = "{attention icon=false} 🔔 Callout"


class CautionDiv(FencedDiv):
    myst_directive = "{danger icon=false} ⚠️ Caution"


class PrereqDiv(FencedDiv):
    myst_directive = "{note icon=false} ✅ Prerequisites"


class ChecklistDiv(FencedDiv):
    myst_directive = "{note icon=false} 📝 Checklist"


class ChallengeDiv(FencedDiv):
    myst_directive = "{tip icon=false} ⚡️ Challenge"


class HintDiv(FencedDiv):
    myst_directive = "{hint .dropdown icon=false} 💡 Hint"


class SolutionDiv(FencedDiv):
    myst_directive = "{hint .dropdown icon=false} Solution"


class DiscussionDiv(FencedDiv):
    myst_directive = "{tip icon=false} 💬 Discussion"


class TestimonialDiv(FencedDiv):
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
        result = [f"{self.start_marker}{self.tab_item_directive(heading)}"]
        i += 1
        while i < (len(self.lines) - 1) and not self.lines[i].startswith("### "):
            result.append(self.lines[i])
            i += 1
        result.append(self.end_marker)
        return result, i

    def to_myst(self) -> list[str]:
        """Convert lines to MyST syntax, handling nested tab items.
        
        Returns:
            list[str]: The lines converted to MyST syntax, with nested tab items
                converted to MyST tab-item divs.
        """
        result = []
        result.append(f"{self.start_marker}:{self.myst_directive}")
        i = 0
        while i < len(self.lines):
            if self.lines[i].startswith("### "):
                tab_result, i = self.item_to_myst(i)
                result += tab_result
            else:
                result.append(self.lines[i])
                i += 1
        result.append(f"{self.end_marker}:")
        # This isn't stable if this is nested then the outer div will need longer marker.
        # We need this to extend all parent divs
        # Or we just say tabs only supported at top level.
        return result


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
    myst_directive = "{code}"

    def __init__(self, lines: list[str], language: str, start_marker: str = "```", end_marker: str | None = None):
        """Initialize a CodeBlockDiv with the given lines, marker, and language.

        Args:
            lines (list[str]): The lines comprising the fenced div element.
            marker (str): The marker used to fence the div element (e.g. '```').
            language (str): The language of the code block (e.g. 'python').
        """
        super().__init__(lines, start_marker, end_marker)
        self.language = language
        if any(char != "`" for char in start_marker.strip()):
            raise ValueError(f"Start marker for code block must be backticks: '{start_marker}'")
        if start_marker != end_marker and any(char != "`" for char in end_marker.strip()):
            raise ValueError(f"End marker for code block must be backticks: '{end_marker}'")

    def to_myst(self) -> list[str]:
        """Convert lines to MyST syntax, adding the language to the code directive."""
        result = [f"{self.start_marker}{self.myst_directive} {self.language}"] + self.lines + [self.end_marker]
        return result


# def match_fence(line: str) -> Fence | None:
#     """Match the fence of a fenced div element.

#     Args:
#         line (str): The line to match against the fence patterns.

#     Returns:
#         Fence | None: An instance of FenceStart or FenceEnd if the line matches a fence,
#             or None if it does not match any fence.
#     """
#     marker_pattern: str = r"(\s*(?::{3,}|`{3,}))"  # match at least 3 colons or at least 3 backticks, with optional leading whitespace 
#     directive_pattern: str = r"(.+)"               # match any characters except trailing whitespace (greedy)

#     end_match: re.Match | None = re.match(rf"^{marker_pattern}\s*$", line)
#     if end_match is not None:
#         return FenceEnd(end_match.group(1))

#     # Line cannot be both a start and end fence so only check for start if end is None
#     start_match: re.Match | None = re.match(rf"^{marker_pattern}\s*{directive_pattern}\s*$", line)
#     if start_match is not None:
#         return FenceStart(start_match.group(1), start_match.group(2))


# TOOD: we know the div type after the first line, so we should be able to create a fenced div before
# we process the inner lines.
def make_div(lines: list[str], directive: str, start_marker: str, end_marker: str | None = None) -> FencedDiv:
    """Return the appropriate FencedDiv subclass for the given lines.

    Args:
        lines (list[str]): The lines comprising the fenced div element.

    Returns:
        FencedDiv: An instance of the appropriate FencedDiv subclass for the given lines.

    Raises:
        FenceDirectiveError: If the directive is unknown.
    """
    if directive == "questions":
        return QuestionsDiv(lines, start_marker)
    elif directive == "objectives":
        return ObjectivesDiv(lines, start_marker)
    elif directive == "keypoints":
        return KeyPointsDiv(lines, start_marker)
    elif directive == "instructor":
        return InstructorDiv(lines, start_marker)
    elif directive == "callout":
        return CalloutDiv(lines, start_marker)
    elif directive == "caution":
        return CautionDiv(lines, start_marker)
    elif directive == "prereq":
        return PrereqDiv(lines, start_marker)
    elif directive == "checklist":
        return ChecklistDiv(lines, start_marker)
    elif directive == "challenge":
        return ChallengeDiv(lines, start_marker)
    elif directive == "hint":
        return HintDiv(lines, start_marker)
    elif directive == "solution":
        return SolutionDiv(lines, start_marker)
    elif directive == "discussion":
        return DiscussionDiv(lines, start_marker)
    elif directive == "testimonial":
        return TestimonialDiv(lines, start_marker)
    elif directive == "tab":
        return TabDiv(lines, start_marker)
    elif directive == "group-tab":
        return GroupTabDiv(lines, start_marker)
    elif start_marker.strip().startswith("```"):
        return CodeBlockDiv(lines, start_marker, directive)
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

    def convert_from(self, i: int, depth: int = 0) -> tuple[list[str], int]:
        """Process lines from index i, returning (result, next_i).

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
                j = i + 1
                # At this point we know what kind of div we have

                # Recursively convert the body (inner divs are converted first)
                inner, j = self.convert_from(j, depth + 1)

                # j now points at the closing fence of this div
                close = self.lines[j]

                # Assemble and convert this div with its already-converted body
                div_lines = [line] + inner + [close]
                try:
                    div = fence.fenced_div(div_lines)
                except FenceDirectiveError as e:
                    # Re-raise as DivConversionError with the line number of the start fence
                    raise DivConversionError(f"Failed to create fenced div from directive '{line}'.", i) from e

                i = j + 1  # Move past the closing fence for the next iteration

                if not self.instructor and isinstance(div, InstructorDiv):
                    # Skip instructor notes if the flag is not set
                    continue

                if isinstance(div, CodeBlockDiv) and depth == 0:
                    if div.language == self.language:
                        # convert any top-level code block with the specified language to a code-cell
                        div.myst_directive = "{code-cell}"

                    if div.language == "output":
                        continue  # skip output blocks entirely

                if isinstance(div, TabDiv) and depth > 0:
                    raise DivConversionError(f"Nested tab divs are not supported.", i)

                result += div.to_myst()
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
