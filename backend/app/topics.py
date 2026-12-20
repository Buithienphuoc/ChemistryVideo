"""Topic registry. Each topic owns matching keywords and a reviewed lesson script.

In a production version an LLM would draft the script (same Scene schema) and these
hand-written scripts would serve as the validated fallback. Adding a new STEM topic =
adding one entry here (and, if needed, a new scene type in render.py).
"""
import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Topic:
    id: str
    title: str
    subject: str
    example_query: str
    keywords: list[set[str]]  # any of these keyword-sets fully present => match
    scenes: list[dict] = field(default_factory=list)


PH = Topic(
    id="chemistry/ph_scale",
    title="How does the pH scale work?",
    subject="Chemistry",
    example_query="How does the pH scale work?",
    keywords=[{"ph"}, {"acid", "base"}, {"acidic", "basic"}],
    scenes=[
        {"type": "title", "title": "How does the pH scale work?", "subtitle": "Acids, bases and the numbers in between",
         "narration": "How does the pH scale work? In the next minute, we will see what pH measures, how to read the scale, and why each step matters so much."},
        {"type": "bullets", "title": "What pH measures",
         "bullets": ["pH tells us how acidic or basic a solution is", "It depends on hydrogen ions, H\u207a, in the water", "More H\u207a ions means more acidic, and a lower pH"],
         "narration": "pH tells us how acidic or basic a solution is. It depends on how many hydrogen ions are dissolved in the water. The more hydrogen ions there are, the more acidic the solution, and the lower its pH."},
        {"type": "ph_scale", "title": "Reading the scale from 0 to 14",
         "markers": [[2, "Lemon juice"], [5, "Coffee"], [7, "Pure water"], [9, "Baking soda"], [13, "Bleach"]],
         "narration": "The scale runs from zero to fourteen. Below seven is acidic, like lemon juice at two or coffee at five. Exactly seven is neutral, like pure water. Above seven is basic, like baking soda at nine, and bleach at thirteen."},
        {"type": "log_bars", "title": "Each step is ten times stronger",
         "bars": [["pH 6", 1], ["pH 5", 10], ["pH 4", 100]],
         "narration": "Here is the key idea. The scale is logarithmic. Each step down means ten times more hydrogen ions. So a solution at pH four is ten times more acidic than pH five, and one hundred times more acidic than pH six."},
        {"type": "bullets", "title": "Summary",
         "bullets": ["pH measures hydrogen ion concentration", "Below 7 is acidic, 7 is neutral, above 7 is basic", "One pH step = 10\u00d7 change in acidity"],
         "narration": "To sum up. pH measures hydrogen ion concentration. Below seven is acidic, seven is neutral, and above seven is basic. And every single step on the scale is a tenfold change."},
    ],
)

COVALENT = Topic(
    id="chemistry/covalent_bond",
    title="Why do atoms form covalent bonds?",
    subject="Chemistry",
    example_query="Why do atoms form covalent bonds?",
    keywords=[{"why", "covalent"}, {"covalent", "form"}, {"covalent", "bond"}],
    scenes=[
        {"type": "title", "title": "Why do atoms form covalent bonds?", "subtitle": "Sharing electrons to become stable",
         "narration": "Why do atoms form covalent bonds? The short answer is: to become more stable by sharing electrons. Let's see what that means."},
        {"type": "bullets", "title": "Atoms want a full outer shell",
         "bullets": ["Electrons sit in shells around the nucleus", "A full outer shell is the most stable arrangement", "Hydrogen needs 2 electrons, most other atoms need 8"],
         "narration": "Electrons are arranged in shells around the nucleus. Atoms are most stable when their outer shell is full. For hydrogen, that means two electrons. For most other atoms, like oxygen, it means eight. This is called the octet rule."},
        {"type": "share", "title": "Two hydrogen atoms share a pair",
         "left": ["H", 1], "right": ["H", 1], "result": "H\u2082",
         "narration": "A single hydrogen atom has only one electron. When two hydrogen atoms come close, they each share their electron. The shared pair belongs to both atoms, so each one now feels like it has two. That shared pair is a covalent bond."},
        {"type": "water", "title": "Water: oxygen shares with two hydrogens",
         "narration": "Water works the same way. Oxygen has six outer electrons and needs two more. It shares one pair with each hydrogen atom. Now oxygen has a full set of eight, and each hydrogen has two."},
        {"type": "bullets", "title": "Summary",
         "bullets": ["Atoms are most stable with a full outer shell", "Non-metals reach it by sharing electron pairs", "Each shared pair is one covalent bond"],
         "narration": "So, atoms form covalent bonds because sharing electrons lets every atom reach a full outer shell. Each shared pair of electrons is one covalent bond, holding the atoms together."},
    ],
)

IONIC_VS_COVALENT = Topic(
    id="chemistry/ionic_vs_covalent",
    title="What is the difference between ionic and covalent bonding?",
    subject="Chemistry",
    example_query="What is the difference between ionic and covalent bonding?",
    keywords=[{"ionic", "covalent"}, {"ionic", "difference"}, {"ionic"}],
    scenes=[
        {"type": "title", "title": "Ionic vs covalent bonding", "subtitle": "Giving electrons away, or sharing them",
         "narration": "What is the difference between ionic and covalent bonding? Both help atoms get a full outer shell, but they do it in very different ways."},
        {"type": "transfer", "title": "Ionic: one atom gives, one atom takes",
         "narration": "In an ionic bond, one atom gives an electron away completely. Sodium hands its single outer electron to chlorine. Sodium becomes a positive ion, chlorine becomes a negative ion, and the opposite charges pull them together. That is table salt."},
        {"type": "share", "title": "Covalent: atoms share electron pairs",
         "left": ["Cl", 7], "right": ["Cl", 7], "result": "Cl\u2082",
         "narration": "In a covalent bond, no electron is given away. Two chlorine atoms each have seven outer electrons. They share one pair, so both reach eight. The atoms stay neutral, held together by the shared pair."},
        {"type": "table", "title": "Side by side",
         "headers": ["", "Ionic", "Covalent"],
         "rows": [["Electrons", "Transferred", "Shared"], ["Between", "Metal + non-metal", "Non-metals"], ["Example", "NaCl (salt)", "H\u2082O (water)"], ["Melting point", "High", "Usually low"]],
         "narration": "Side by side: ionic bonds transfer electrons, usually between a metal and a non-metal, like sodium chloride, and they tend to have high melting points. Covalent bonds share electrons between non-metals, like water, and usually melt at lower temperatures."},
        {"type": "bullets", "title": "Summary",
         "bullets": ["Ionic = electrons transferred, ions attract", "Covalent = electrons shared between atoms", "Both lead to full outer shells"],
         "narration": "Remember it like this. Ionic means electrons are transferred and the ions attract. Covalent means electrons are shared. Either way, the atoms end up with full outer shells."},
    ],
)

REGISTRY: list[Topic] = [PH, IONIC_VS_COVALENT, COVALENT]  # order matters: ionic before covalent


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


def resolve(query: str) -> Optional[Topic]:
    words = _words(query)
    for topic in REGISTRY:
        if any(ks <= words for ks in topic.keywords):
            return topic
    return None


def validate_script(scenes: list[dict]) -> list[str]:
    """Quality gate for a script (hand-written or LLM-drafted)."""
    problems = []
    if not 3 <= len(scenes) <= 8:
        problems.append(f"expected 3-8 scenes, got {len(scenes)}")
    for i, s in enumerate(scenes):
        n = s.get("narration", "")
        if not s.get("title"):
            problems.append(f"scene {i}: missing title")
        if not 8 <= len(n.split()) <= 90:
            problems.append(f"scene {i}: narration length {len(n.split())} words out of range")
    return problems
