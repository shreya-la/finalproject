The system does not use a database; all data is held in memory while a project is analysed. The Entity Relationship diagram in Figure S5.2 therefore shows the logical data model: the entities the system works with and how they are related.

![Figure S5.2: ER diagram of the data handled by the system](er.png){width=5.6}

- A **Project** is the code base being analysed. It contains many **Source Files**.
- A source file contains zero or more **Findings**. A finding is one use of a cryptographic algorithm and records the line, the algorithm, the purpose and the key size.
- Each finding refers to one **Algorithm** in the knowledge base, which gives its threat category and vulnerability.
- A source file with at least one finding becomes a **Component**, which carries the sensitivity, exposure, risk and effort. A component may depend on other components.
- Each vulnerable finding receives one **Recommendation**, which names the replacement and the standard.
- A **Migration Plan** assigns every vulnerable component to one **Phase**. A plan is produced by one **Solver** and has an energy.
