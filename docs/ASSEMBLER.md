# Wulfgaard Works | ASSEMBLER

**Structured Prompt Composition**  
*Chance, with craftsmanship.*

## Phase I-A — Grammar and parser

Target release: Wulfgaard Works v0.10.0. Development branch: `dev/0.10.0`.
This milestone implements the standalone parser only. It does not load files,
resolve choices, consume a seed, or register a ComfyUI node. Existing Resolution
Instruments and package version metadata are unchanged.

### Public API

```python
from assembler import parse_template, ParseError

try:
    tree = parse_template("A {young|old} woman with __hair/color__ hair.")
    print(tree)
except ParseError as exc:
    print(exc.code, exc.line, exc.column, exc.message)
```

The parser returns an immutable `Sequence` of `Literal`, `Choice`, and
`WildcardReference` objects. A `Choice` has ordered `Alternative` objects;
each contains a `Sequence` and an exact `Decimal` selection weight. All AST
objects carry a half-open `Span(start, end)` in original Python string character
offsets. Spans refer to the source, not the unescaped text. Error offsets are
zero-based; line and column are one-based, with LF as the line separator.
This tree is the contract for the next milestones, not a serialized manifest.

### Supported grammar

| Input | Interpretation |
| --- | --- |
| `A beautiful landscape` | Literal text |
| `{red\|blue}` | Two independent alternatives for a single selection |
| `__color__` | Wildcard reference |
| `__appearance/hair/color__` | Hierarchical wildcard reference |
| `{3::red\|1::blue}` | Relative selection weights |
| `{red\|{light\|dark} blue}` | Nested choice |
| `{wearing glasses\|}` | Optional inclusion |
| `\{literal\}` | Escaped braces |

Conceptual grammar (whitespace is not implicitly removed):

```text
sequence    := (literal | choice | reference)*
choice      := "{" alternative ("|" alternative)* "}"
alternative := [weight "::"] sequence
reference   := "__" relative_name "__"
```

Within a choice, unescaped `|` and `}` terminate the current alternative.
Outside choices, `|` is ordinary text. Unmatched braces and unterminated
references are errors. A single-alternative or empty group is legal.
Whitespace and Unicode are preserved in literal text. Duplicates remain
separate alternatives. A reference can contain Unicode letters or numbers,
ASCII spaces, underscores, periods, hyphens, plus signs, and slash-separated
segments. Leading/trailing whitespace, empty segments, `.` and `..`, absolute
paths, and backslash separators are rejected. Reference names retain source
case: normalization and filesystem containment belong to Phase I-B.

At the start of an alternative, a single token followed by `::` is reserved
for a weight (optional surrounding horizontal whitespace). Plain finite
signed decimals are accepted, with a 64-character token limit; negative
values and malformed weights are errors. Default weight is 1. Zero is legal
but at least one alternative in each group must have positive weight. Whitespace
after `::` is literal. Escape the first colon if a leading `::` pattern is
intended as text, e.g. `{2\::green|blue}`. Selection weights are distinct from
model prompt emphasis and future budget retention priority.

A backslash escapes `{`, `}`, `|`, `\`, `_`, `:`, and `$`. Other backslashes,
including a trailing backslash, are preserved. To write literal wildcard
markers, escape each opening and closing pair's first underscore:
`\__color\__`. The source length limit defaults to 1,000,000 characters;
choice nesting defaults to 64, with a configurable maximum of 128.

Globs (`__hair/*__`), conventional multi-select prefixes (`{2$$a|b}`), and
simple dotted binding forms (`{{operative.name}}`) are explicitly rejected
rather than silently interpreted as supported features. Additional future
syntax has not been specified or implemented.

### Local acceptance

From the repository root:

```powershell
python -m unittest discover -s tests -p "test_assembler_parser.py" -v
python -m unittest discover -s tests
```

The first command is the focused standalone test suite. The second is the
existing repository-wide regression command. Run the existing JavaScript
regression suite as well if available (`node tests/test_readout.cjs`).
The Phase I-A delivery was tested with Python 3.13.5 in isolation; the full
repository and ComfyUI runtime must still be checked locally.

### Next milestone

Phase I-B: authorized library roots, deterministic file discovery, UTF-8 TXT
loading, nested folder identifiers, diagnostics, and file-change detection.
Phase I-C: resolution against the tree using isolated random state, bounded
expansion, cycle detection, and a selection trace. No frontend or structured
relational library work is included in this milestone.

Made by Wulfgaard Works.  
*Modern technology. Old-fashioned craftsmanship.*
