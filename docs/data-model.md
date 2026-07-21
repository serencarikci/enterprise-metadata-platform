# Metadata data model

| Concept | Table |
|---------|-------|
| Catalog | `catalogs` |
| Entity | `table_assets` |
| Attribute | `column_assets` |
| Attribute type | `normalized_data_type` / `native_data_type` |
| Keys | PK flags + `constraint_assets` |
| Relationships | `relationship_assets` |
| Profiling | `profile_executions` / `column_profiles` |

```mermaid
erDiagram
  DATA_SOURCE ||--o{ METADATA_SCAN : has
  METADATA_SCAN ||--o{ SCHEMA_ASSET : contains
  SCHEMA_ASSET ||--o{ TABLE_ASSET : contains
  TABLE_ASSET ||--o{ COLUMN_ASSET : contains
  TABLE_ASSET ||--o{ CONSTRAINT_ASSET : has
  TABLE_ASSET ||--o{ INDEX_ASSET : has
  METADATA_SCAN ||--o{ RELATIONSHIP_ASSET : has
  METADATA_SCAN ||--o{ LINEAGE_NODE : has
  LINEAGE_NODE ||--o{ LINEAGE_EDGE : connects
  TABLE_ASSET ||--o{ PROFILE_EXECUTION : profiles
  PROFILE_EXECUTION ||--o{ COLUMN_PROFILE : produces
```

IDs are UUIDs. Uniqueness is scoped per scan so historical snapshots stay intact.
