# Task descriptions

One file per issue, from #2 to #19. Issue #1 (repository setup) has none. Each file stands on
its own: it repeats the project context, says what already exists, and lists the goal, tasks,
acceptance criteria, required tests, suggested commits, the pull request title and body, what is
out of scope and the working rules. Start a task only when every issue it is blocked by is
merged into `main`.

`_template.md` is the model for new tasks.

## Order

| Stage | Tasks | Can run in parallel |
|---|---|---|
| M1 Data & ODE | [02](02-data-loader.md), [03](03-rk4-solver.md), [04](04-parameter-table.md), [05](05-ode-seir.md) | 02, 03, 04 (and 15) right after the setup; 05 after 03 and 04 |
| M2 Network model | [06](06-temporal-network.md), [07](07-network-seir.md), [08](08-monte-carlo.md) | 06 alongside 03 to 05 |
| M3 Experiments | [09](09-exp1-ode-vs-network.md), [10](10-exp2-spreaders-by-role.md), [11](11-exp3-vaccination.md), [12](12-exp4-detection-threshold.md), [13](13-parameter-sensitivity.md), [14](14-end-to-end.md) | 09 to 13 together after 08 |
| M4 Paper | [15](15-paper-skeleton.md), [16](16-paper-methods.md), [17](17-paper-results.md), [18](18-paper-intro-discussion.md) | 15 any time; 16 alongside the experiments |
| M5 Release | [19](19-release.md) | last |

## Dependency graph

```mermaid
graph LR
  T1[01 setup] --> T2[02 data]
  T1 --> T3[03 rk4]
  T1 --> T4[04 params]
  T1 --> T15[15 paper skeleton]
  T3 --> T5[05 ode]
  T4 --> T5
  T2 --> T6[06 network]
  T4 --> T7[07 network seir]
  T6 --> T7
  T7 --> T8[08 monte carlo]
  T5 --> T9[09 exp1]
  T8 --> T9
  T8 --> T10[10 exp2]
  T8 --> T11[11 exp3]
  T8 --> T12[12 exp4]
  T8 --> T13[13 exp5]
  T9 & T10 & T11 & T12 & T13 --> T14[14 end to end]
  T5 & T7 & T15 --> T16[16 methods]
  T9 & T10 & T11 & T12 & T13 & T16 --> T17[17 results]
  T17 --> T18[18 intro and discussion]
  T14 & T18 --> T19[19 release]
```

Critical path: 01 → 02 → 06 → 07 → 08 → 12 (or any experiment) → 17 → 18 → 19.

## How to use a task file

1. Check that every blocker is merged and pull `main`.
2. Create the branch named in the file.
3. Give the whole file as the task description.
4. Review the commits, then push the branch and open the pull request with the title and body
   from the file.
