# Synthetic station records · data card

**Source.** Generated locally from integers and a seeded pseudorandom generator. There are no real station readings, people, private papers or scientific claims. No dataset download is required. The site's small hand-authored examples are separate from scored requests.

**Construction.** Each record contains an identifier, a six-digit retest value, its reversed digits as the initial reading and a unique positional source marker. The target has a distractor with an extra B suffix. The prompt asks for the retest count and an exact source. The initial reading can coincide with its reversal. An answer without the right citation earns no credit.

**Distribution.** Each full cell has 480 seeds. Even seeds use English records and odd seeds use Chinese. Every fifth case omits the target, yielding 96 negative controls. Positive cases rotate among 10%, 50% and 90% nominal depth. Language refers to the records and question. Output instructions are in English in both conditions.

**Limitations.** Regular templates and fixed IDs favor direct pattern retrieval. Position and language are deterministic. Seed blocks are public, unsuitable as a hidden test set. Do not interpret the scores as broad language proficiency. Real documents would need separate permissions, source annotation and fresh evaluation criteria.
