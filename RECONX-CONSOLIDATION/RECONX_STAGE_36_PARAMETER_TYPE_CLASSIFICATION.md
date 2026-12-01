# ReconX Stage 36 — Parameter Type Classification Report

## 1. Structural Type Normalization (`map_structural_type`, `_map_gql_type`)

When `enable_type_normalization=True`, Stage 36 maps schema and format declarations without losing raw provenance (`declared_type`, `declared_format`):

| Schema / Format Input | Canonical `ParameterStructuralType` |
|---|---|
| Non-empty `enum` list | `enum` (`ENUM`) |
| `format: "uuid"` | `uuid` (`UUID`) |
| `format: "email"` | `email` (`EMAIL`) |
| `format: "uri" / "url" / "uri-reference"` | `URI/URL` (`URI_URL`) |
| `format: "date"` / `"date-time"` | `date` / `date-time` (`DATE` / `DATE_TIME`) |
| `format: "binary" / "byte"` or `type: "file"` / GQL `Upload` | `file/binary` (`FILE_BINARY`) |
| `string` / GQL `String` / GQL `ID` | `string` (`STRING`) |
| `integer` / GQL `Int` | `integer` (`INTEGER`) |
| `number` / `float` / GQL `Float` | `number` (`NUMBER`) |
| `boolean` / GQL `Boolean` | `boolean` (`BOOLEAN`) |
| `array` or query `items[]` bracket notation | `array` (`ARRAY`) |
| `object` or GQL list `[Type]` | `object` (`OBJECT`) |
| Undetermined URL query/JS reference/dynamic expression | `unknown` (`UNKNOWN`) |

Query-string and dynamic JS parameters stay `unknown` (except unambiguous `items[]` bracket syntax) to avoid inventing strong server validation contracts solely from unvalidated client values. Cross-source disagreements (e.g., `integer` in spec vs `string` observed) emit `ParameterConflictKind.TYPE_CONFLICT`.
