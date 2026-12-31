# Numbers of the manuscript and their origin

Every number of `manuscript.md`, from its title to the section on code and data
availability, with the versioned file it is taken from and the passage that
holds it. Each of those files names the command that produces its numbers, or
the article they were read in. `tests/test_manuscript.py` checks that every
passage is in its source and that no number of the manuscript is missing here.
Numbers of tests and figures, dates and years of references are not listed.

- values: 40
  section: Models
  source: docs/model.md
  passage: Forty areas, each with two excitatory populations

- values: 0.63, 80%
  section: Models
  source: README.md
  passage: levels off at 0.63, below the 80% reported for a strong stimulus

- values: 30
  section: Models
  source: docs/model.md
  passage: the 30 areas (75%) highest in the hierarchy

- values: 60
  section: Models
  source: predictions/parameter-budget.md
  passage: 60 pA, decision 15

- values: 1.45, 2.46
  section: Models, test 7
  source: docs/model.md
  passage: two stable states for D_v between 1.45 and 2.46 mV

- values: 98.75%
  section: Decision rules
  source: docs/decisions.md
  passage: The level of the intervals is raised to 98.75%

- values: 0.05
  section: Decision rules
  source: docs/decisions.md
  passage: The family-wise rate of 0.05 therefore holds

- values: 39, 10
  section: Test 1
  source: predictions/test-1-brainstem-specificity.result.md
  passage: | Sessions of the article | 39 | 10 |

- values: 2
  section: Test 1
  source: predictions/test-1-brainstem-specificity.result.md
  passage: The frozen rules keep 2 sessions from 2 animals

- values: 3
  section: Test 1
  source: predictions/test-1-brainstem-specificity.result.md
  passage: the rule requires three animals

- values: 459, 139
  section: Test 1, replication
  source: predictions/test-1-brainstem-specificity.result.md
  passage: The release holds 459 sessions from 139 animals

- values: 901
  section: Test 1, replication
  source: predictions/test-1-brainstem-specificity.result.md
  passage: 901 trials with a stimulus and no choice over 459 sessions

- values: 0, 125
  section: Test 1, replication
  source: predictions/test-1-brainstem-specificity.result.md
  passage: spike counts from 0 to 125 ms

- values: 88, 62, 0.055, 0.107
  section: Test 1, replication
  source: predictions/test-1-brainstem-specificity.result.md
  passage: | Midbrain reticular nucleus | 88 / 62 | 0.602 | 0.514 | 0.055 to 0.107 |

- values: 22, 0.006, 0.121
  section: Test 1, replication
  source: predictions/test-1-brainstem-specificity.result.md
  passage: | Primary visual cortex | 28 / 22 | 0.570 | 0.513 | 0.006 to 0.121 |

- values: 40, 90
  section: Test 2
  source: predictions/test-2-temporal-order.md
  passage: The brainstem leads area 9/46d by 40 to 90 ms

- values: 3
  section: Test 2
  source: predictions/test-2-temporal-order.result.md
  passage: 3 of them, from 3 animals, have 12 detected and 12 missed trials

- values: 0, 125
  section: Test 2
  source: predictions/test-2-temporal-order.result.md
  passage: Between 0 and 125 ms after stimulus onset

- values: -0.254, 0.327, -0.134, 0.127
  section: Test 2
  source: predictions/test-2-temporal-order.result.md
  passage: reticular nucleus -0.134 to 0.127, motor cortex -0.254 to 0.327

- values: 300%, 80%
  section: Test 3
  source: predictions/test-3-switch-lesion.md
  passage: rises to 300% of its intact value at 80% lesion

- values: 78.4%
  section: Test 3
  source: predictions/test-3-switch-lesion.md
  passage: | 100% | 0 pA | 1.148 | 78.4% |

- values: 19.5, 35
  section: Test 3
  source: predictions/test-3-switch-lesion.result.md
  passage: | Control | 35 | 19.5 | 0.9 |

- values: 30.3, 17
  section: Test 3
  source: predictions/test-3-switch-lesion.result.md
  passage: | Bilateral lesion | 17 | 30.3 | 2.4 |

- values: 3.8, 17.8
  section: Test 3, abstract
  source: predictions/test-3-switch-lesion.result.md
  passage: | As read | 3.8 to 17.8 | for A |

- values: 2.5, 18.1
  section: Test 3
  source: predictions/test-3-switch-lesion.result.md
  passage: one pixel | 2.5 to 18.1 | for A |

- values: -1.4, 19.2
  section: Test 3
  source: predictions/test-3-switch-lesion.result.md
  passage: | The same, four pixels | -1.4 to 19.2 | inconclusive |

- values: 1.55
  section: Test 3
  source: predictions/test-3-switch-lesion.result.md
  passage: the dose is multiplied by 1.55

- values: 30
  section: Test 4
  source: predictions/test-4-recovery-order.result.md
  passage: 30 anaesthetised participants and 30 controls

- values: -0.75, -1.43, -0.07
  section: Test 4
  source: predictions/test-4-recovery-order.result.md
  passage: | Accuracy | AM minus MP | -0.75 | -1.43 to -0.07 |

- values: -1.75, -2.43, -1.07
  section: Test 4
  source: predictions/test-4-recovery-order.result.md
  passage: | Accuracy | AM minus PVT | -1.75 | -2.43 to -1.07 |

- values: -0.60, -1.39, 0.19
  section: Test 4
  source: predictions/test-4-recovery-order.result.md
  passage: | Speed | AM minus MP | -0.60 | -1.39 to 0.19 |

- values: -0.65, -1.56, 0.26
  section: Test 4
  source: predictions/test-4-recovery-order.result.md
  passage: | Speed | AM minus PVT | -0.65 | -1.56 to 0.26 |

- values: 0.33
  section: Test 4
  source: predictions/test-4-recovery-order.result.md
  passage: Accuracy on AM starts 0.33 standard deviations below the controls

- values: 15
  section: Test 5
  source: predictions/test-5-pain-without-ignition.result.md
  passage: fifteen times for 4 s

- values: 39
  section: Test 5
  source: predictions/test-5-pain-without-ignition.result.md
  passage: 39 participants, none left out.

- values: 0.002, -0.0215, 0.0255
  section: Test 5
  source: predictions/test-5-pain-without-ignition.result.md
  passage: | Brainstem mask beyond the cortex | +0.002 | -0.0215 to +0.0255 | 18 of 39 |

- values: 0.018, -0.026, 0.062
  section: Test 5
  source: predictions/test-5-pain-without-ignition.result.md
  passage: | Cortex beyond the brainstem mask | +0.018 | -0.026 to +0.062 | 27 of 39 |

- values: -0.006, -0.013, 0.002, 0.021, -0.026, 0.068
  section: Test 5
  source: predictions/test-5-pain-without-ignition.result.md
  passage: | ANTs | -0.006 | -0.013 to +0.002 | +0.021 | -0.026 to +0.068 |

- values: 39
  section: Test 5
  source: predictions/test-5-pain-without-ignition.result.md
  passage: The insular cortex responds to heat in 39 of 39 participants

- values: 15
  section: Limits
  source: predictions/test-5-pain-without-ignition.result.md
  passage: With fifteen trials per participant

- values: 4, 64
  section: Limits
  source: predictions/test-5-pain-without-ignition.result.md
  passage: The slices are 4 mm thick and the mask is 64 voxels on average

- values: 18, 17
  section: Test 6
  source: predictions/test-6-cortical-stimulation.result.md
  passage: ## Deep stimulation, highest current: 18 sessions, 17 animals

- values: 18
  section: Test 6
  source: predictions/test-6-cortical-stimulation.result.md
  passage: | 2 to 50 ms | 18 | 18 |

- values: 200, 500, 9, 4, 0.82, 4.11
  section: Test 6
  source: predictions/test-6-cortical-stimulation.result.md
  passage: | 200 to 500 ms | 9 | 4 | 2.16 to 5.92 | 0.57 to 2.58 | 0.82 to 4.11 |

- values: 100, 0.10, 0.20
  section: Test 6
  source: predictions/test-6-cortical-stimulation.result.md
  passage: model A gives no late response to a pulse shorter than about 100 ms, model B gives one on 0.10 to 0.20 of trials

- values: 26, 20
  section: Test 7
  source: predictions/test-7-propofol-transition.result.md
  passage: 26 participants lost the response. It returned before the end of the run in 20 of them.

- values: 2.03, 1.09, 0.94, 0.61, 1.27, 20
  section: Test 7
  source: predictions/test-7-propofol-transition.result.md
  passage: | Effect site, 20 participants | 2.03 (s.d. 0.69) | 1.09 (s.d. 0.41) | 0.94 | 0.61 to 1.27 | 20 of 20 |

- values: 2.46, 1.45
  section: Test 7
  source: predictions/test-7-propofol-transition.md
  passage: Its switch turns off at 2.46 mV on the way up and back on at 1.45 mV on the way down
