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
"""
import argparse
import jupytext
import re
import sys
from abc import ABC


class FencedDiv(ABC):
    directive : str
    myst_directive : str

    def __init__(self, content: list[str], marker: str):
        # m = div_start(content[0], marker=self.carp_marker, directive=self.directive)
        # if m is None:
        #     raise ValueError(f"Fenced div content does not match the expected pattern.")
        # m.group(0)
        # assert is_div_start(content[0], marker=self.carp_marker, directive=self.directive), f"Fenced div content must start with at least 3 colons followed by '{self.directive}'."
        # assert is_div_end(content[-1], marker=self.carp_marker), "Fenced div content must end with at least 3 colons and nothing else."
        self.content: list[str] = content
        self.marker: str = marker

    def to_myst(self) -> list[str]:
        """Convert content to MyST syntax."""
        # new_content = self.content.copy()
        new_content = [line for line in self.content]
        new_content[0] = f"{self.marker}{self.myst_directive}"
        return new_content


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
        """
        heading = self.content[i].split(maxsplit=1)[1]
        result = [f"{self.marker}{self.tab_item_directive(heading)}"]
        i += 1
        while i < (len(self.content) - 1) and not self.content[i].startswith("### "):
            result.append(self.content[i])
            i += 1
        result.append(self.marker)
        return result, i

    def to_myst(self) -> list[str]:
        """Convert content to MyST syntax."""
        result = []
        marker = f"{self.marker}:"  # add colon after marker to allow nested fenced div
        result.append(f"{marker}{self.myst_directive}")
        i = 1
        while i < len(self.content) - 1:
            if self.content[i].startswith("### "):
                tab_result, i = self.item_to_myst(i)
                result += tab_result
            else:
                result.append(self.content[i])
                i += 1
        result.append(f"{marker}")
        return result


class GroupTabDiv(TabDiv):
    directive = "group-tab"

    def tab_item_directive(self, heading: str) -> str:
        """Return the MyST tab-item directive with the given heading."""
        # convert heading to lowercase and replace spaces with hyphens
        sync = heading.lower().replace(" ", "-")
        return f"{{tab-item sync={sync}}} {heading}"


class CodeBlockDiv(FencedDiv):
    myst_directive = "{code}"

    def __init__(self, content: list[str], marker: str, directive: str):
        self.directive = directive
        super().__init__(content, marker)

    def to_myst(self) -> list[str]:
        new_content = self.content.copy()
        new_content[0] = f"{self.marker}{self.myst_directive} {self.directive}"
        return new_content


class FenceMatch:
    """The fence of a fenced div element."""
    directive_pattern: str = r"(.+)"  # match any characters except trailing whitespace (greedy)
    marker_pattern: str = r"(\s*(?::{3,}|`{3,}))"  # match at least 3 colons or at least 3 backticks, with optional leading whitespace 

    def __init__(self, line: str):
        self._line: str = line
        self._end: re.Match | None = re.match(rf"^{self.marker_pattern}\s*$", self._line)

        # Line cannot be both a start and end fence so only check for start if end is None
        start = None
        if self._end is None:
            start: re.Match | None = re.match(rf"^{self.marker_pattern}\s*{self.directive_pattern}\s*$", self._line)
        self._start: re.Match | None = start

    @property
    def line(self) -> str:
        return self._line

    def is_start(self) -> bool:
        return self._start is not None

    def is_end(self) -> bool:
        return self._end is not None

    def fenced_div(self, content: list[str]) -> FencedDiv:
        if not self.is_start():
            raise ValueError(f"Line '{self.line}' is not the start of a fenced div.")

        marker = self._start.group(1)
        directive = self._start.group(2)

        if directive == QuestionsDiv.directive:
            return QuestionsDiv(content, marker)
        elif directive == ObjectivesDiv.directive:
            return ObjectivesDiv(content, marker)
        elif directive == KeyPointsDiv.directive:
            return KeyPointsDiv(content, marker)
        elif directive == InstructorDiv.directive:
            return InstructorDiv(content, marker)
        elif directive == CalloutDiv.directive:
            return CalloutDiv(content, marker)
        elif directive == CautionDiv.directive:
            return CautionDiv(content, marker)
        elif directive == PrereqDiv.directive:
            return PrereqDiv(content, marker)
        elif directive == ChecklistDiv.directive:
            return ChecklistDiv(content, marker)
        elif directive == ChallengeDiv.directive:
            return ChallengeDiv(content, marker)
        elif directive == HintDiv.directive:
            return HintDiv(content, marker)
        elif directive == SolutionDiv.directive:
            return SolutionDiv(content, marker)
        elif directive == DiscussionDiv.directive:
            return DiscussionDiv(content, marker)
        elif directive == TestimonialDiv.directive:
            return TestimonialDiv(content, marker)
        elif directive == TabDiv.directive:
            return TabDiv(content, marker)
        elif directive == GroupTabDiv.directive:
            return GroupTabDiv(content, marker)
        elif marker.strip().startswith("```"):
            return CodeBlockDiv(content, marker, directive)
        else:
            raise ValueError(f"Unknown fenced div directive: '{self._line}'.")


def convert_fenced_divs(lines: list[str], instructor: bool = False, language: str = "python") -> list[str]:
    """Recursively convert all fenced div elements in lines to MyST syntax.

    Handles nested divs (e.g. a solution block inside a challenge block) by
    converting the innermost div first, then working outwards.
    """

    def convert_from(i: int, depth: int = 0) -> tuple[list[str], int]:
        """Process lines from index i, returning (result, next_i).

        Stops and returns when a closing fence is encountered (so the caller
        can collect it as the closing line of its own div), or at end of input.
        """
        result = []
        while i < len(lines):
            fence_match = FenceMatch(lines[i])

            if fence_match.is_end():
                # Closing fence of the enclosing div - hand control back to caller
                return result, i
            elif fence_match.is_start():
                i += 1

                # Recursively convert the body (inner divs are converted first)
                inner, i = convert_from(i, depth + 1)

                # i now points at the closing fence of this div
                close = lines[i]
                i += 1

                # Assemble and convert this div with its already-converted body
                div_content = [fence_match.line] + inner + [close]
                div = fence_match.fenced_div(div_content)

                if not instructor and isinstance(div, InstructorDiv):
                    # Skip instructor notes if the flag is not set
                    continue

                if isinstance(div, CodeBlockDiv):
                    if depth == 0 and div.directive == language:
                        # convert any top-level code block with the specified language to a code-cell
                        div.myst_directive = "{code-cell}"

                    if div.directive == "output":
                        continue  # skip output blocks entirely

                result += div.to_myst()
            else:
                result.append(fence_match.line)
                i += 1
        return result, i

    result, _ = convert_from(0)
    return result


def main():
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
        content = file.read().splitlines()

    new_content = convert_fenced_divs(
        content,
        instructor=args.instructor,
        language=args.language
    )

    s = "\n".join(new_content) + "\n"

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
