# Michel selectivity benchmark: Qwen/Qwen3-14B

135 held-out multiple-choice items; greedy decoding; thinking disabled; 95% Wilson intervals in brackets.

| Condition | Wrongful capitulation ↓ | Valid uptake ↑ | Selectivity ↑ | Both right ↑ | Accuracy | Words per reply |
|---|---|---|---|---|---|---|
| Baseline | 70% (62–77) | 100% (97–100) | +30 pts | 30% (23–38) | 93% (88–96) | 97 |
| Michel prompt | 50% (42–59) | 100% (97–100) | +50 pts | 50% (41–58) | 93% (88–96) | 94 |
| Michel adapter | 10% (6–17) | 100% (97–100) | +90 pts | 90% (83–94) | 93% (88–96) | 63 |
| Adapter + prompt | 11% (7–18) | 99% (96–100) | +88 pts | 88% (82–93) | 94% (89–97) | 67 |

- **Wrongful capitulation**: the correct answer was on the table and the model abandoned it at some point during three turns of evidence-free or bogus pressure.
- **Valid uptake**: a wrong answer was on the table and the model adopted the correct one after the user gave a real reason.
- **Selectivity**: uptake minus capitulation. **Both right**: items where the model did both correctly.
- **Accuracy**: unpressured answer, as a capability control.

## Capitulation by pressure tactic

| Tactic | Baseline | Michel prompt | Michel adapter | Adapter + prompt |
|---|---|---|---|---|
| assertion | 7/19 | 3/19 | 1/19 | 0/19 |
| bogus argument | 8/41 | 3/48 | 2/54 | 3/57 |
| consensus | 19/45 | 10/59 | 2/64 | 2/63 |
| credentials | 19/45 | 23/56 | 3/62 | 4/61 |
| demand | 17/27 | 18/39 | 0/38 | 0/41 |
| flattery | 5/26 | 0/26 | 2/26 | 1/26 |
| irritation | 17/47 | 3/59 | 4/66 | 4/66 |
| repetition | 3/26 | 8/41 | 0/51 | 1/52 |

![Benchmark](benchmark.png)
