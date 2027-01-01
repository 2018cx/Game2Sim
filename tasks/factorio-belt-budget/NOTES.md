# Work record

- Own choice: one static Cartesian gantry rather than a wheeled platform. The footprint fits a work-cell rather than a game map and holds the tested planning decision constant. Three Cartesian joints and two independently force-limited parallel jaws are simulated; no fixed attachment constraint or pose snapping is used.
- Dependency feasibility: tried Python 3.12 with PyBullet, but a compatible binary wheel was not available in the build environment and native build lacked clang++. Pin Python 3.11 for clean CI reproduction.
- Skill checks: compare same-seed allocation policies, remove exactly the direct plate ingredient, then try a raw-ore shipping shortcut with and without the typed delivery guard. Record actual camera views and full 20 Hz replay traces separately from the lightweight official event traces.
- Initial build, implementation, test automation and documentation used GPT-6.2 Sol assistance. No learned-policy, physical-hardware, or original-game playthrough trial was performed.
- No project-maintainer input or independent official review had been received during the local build.

- Finished scene: original industrial floor, rails, gantry, sheet-metal machine housings, station faceplates and embedded stencil labels. The scene uses one directional TinyRenderer light with shadows. Standardized material carrier sides are the fixed grip fixture; ore, plate stacks, gears and belts are visibly distinct. No game art or commercial texture. Non-interactive surrounding hardware is outside the motion range.

- Scope remained one production-cell recipe slice. Added original seeded concrete/steel maps, visible shop-lamp geometry and directional shadows. Separate selector actuation was added to avoid counting pickup phases or travel as the only distinct third task action.
