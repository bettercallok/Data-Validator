# Data Validator — Schema DSL Compiler

A multi-phase compiler that transforms a **custom Schema DSL** into executable Python validators with **intelligent error recovery** and **smart data remediation suggestions**.

## Features

- ✅ **Schema DSL Compiler** — Define data schemas using an intuitive domain-specific language
- ✅ **Multi-Phase Compilation** — Lexer → Parser → Semantic Analyzer → Code Generator
- ✅ **Python Code Generation** — Auto-generates Python validators from schemas
- ✅ **Smart Suggestions** — Provides intelligent remediation suggestions for invalid data (boundary clamping, fuzzy matching, case fixing)
- ✅ **Error Recovery** — Handles malformed schemas gracefully with detailed error messages
- ✅ **Comprehensive Testing** — Full test suite covering all compilation phases

## Prerequisites

- **Python 3.8+** (tested on Python 3.9+)
- **pip** (Python package manager)
- **git** (optional, for cloning the repository)

## Installation

### 1. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/Data-Validator.git
cd Data-Validator
```

### 2. Create Virtual Environment (Recommended)
```bash
# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
# On macOS/Linux:
source .venv/bin/activate

# On Windows:
.venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

**Dependencies:**
- `ply` — Python Lex-Yacc for lexing and parsing
- `Jinja2` — Template engine for code generation
- `pytest` — Testing framework

## Quick Start

```bash
# Compile a schema
python3 main.py compile examples/user.schema --listing --ir

# Validate data (valid)
python3 main.py validate output/UserSchemaValidator.py \
  --data '{"username": "alice", "age": 30, "email": "alice@example.com", "role": "admin"}'

# Validate data (invalid — smart suggestions)
python3 main.py validate output/UserSchemaValidator.py \
  --data '{"username": "", "age": 200, "email": "bad", "role": "edtor"}' --json
```

## Schema DSL Syntax

```
define UserSchema {
    username: String, required,
    age: Integer, Range(1, 150), required,
    email: String, Pattern("^[^@]+@[^@]+\.[^@]+$"), required,
    role: String, Enum("admin", "editor", "viewer"), optional
}
```

**Types**: `String`, `Integer`, `Float`, `Boolean`
**Constraints**: `required`, `optional`, `Range(min, max)`, `Pattern("regex")`, `Enum("a", "b", "c")`

## Architecture

```
.schema → Lexer (tokens) → Parser (AST) → Semantic (IR) → CodeGen (.py) → Runtime (validate + suggest)
```

| Phase | Module | Output |
|-------|--------|--------|
| 1. Lexer | `compiler/lexer.py` | Token stream, `.lst` file |
| 2. Parser | `compiler/parser.py` | AST (with error recovery) |
| 3. Semantic | `compiler/semantic.py` | IR (`_ir.json`) |
| 4. CodeGen | `compiler/codegen.py` | Python validator |
| 5. Runtime | `runtime/` | Validation report + suggestions |

## Smart Suggestions

| Input | Error | Suggestion |
|-------|-------|------------|
| `age: 200` | Out of range [1,150] | `150` (boundary clamp) |
| `role: "edtor"` | Not in allowed values | `"editor"` (fuzzy match) |
| `name: "HELLO"` | Pattern `^[a-z]+$` | `"hello"` (case fix) |

## Tests

```bash
# Run all tests
python3 -m pytest tests/ -v

# Run specific test file
python3 -m pytest tests/test_lexer.py -v

# Run tests with coverage
python3 -m pytest tests/ --cov=compiler --cov=runtime
```

## Project Structure

```
.
├── main.py                    # Entry point for compilation and validation
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── .gitignore                 # Git ignore rules
│
├── compiler/                  # Multi-phase compiler modules
│   ├── lexer.py              # Tokenization (Lexical analysis)
│   ├── parser.py             # AST generation (Syntax analysis)
│   ├── semantic.py           # Type checking & IR generation (Semantic analysis)
│   ├── codegen.py            # Python code generation
│   └── __init__.py
│
├── runtime/                   # Validation and suggestion engine
│   ├── validators.py         # Base validator classes
│   ├── smart_suggestions.py  # Intelligent remediation suggestions
│   └── __init__.py
│
├── templates/                 # Jinja2 templates
│   └── validator.py.jinja    # Python validator template
│
├── examples/                  # Example schema files
│   ├── user.schema           # Example user schema
│   ├── product.schema        # Example product schema
│   └── user.lst              # Listing output from lexer
│
├── output/                    # Generated outputs (ignored by git)
│   ├── UserSchemaValidator.py
│   ├── UserSchema_ir.json
│   ├── ProductSchemaValidator.py
│   └── ProductSchema_ir.json
│
└── tests/                     # Test suite
    ├── test_lexer.py         # Lexer tests
    ├── test_parser.py        # Parser tests
    ├── test_semantic.py      # Semantic analyzer tests
    ├── test_codegen.py       # Code generation tests
    ├── test_runtime.py       # Runtime validation tests
    ├── test_integration.py   # End-to-end integration tests
    └── __init__.py
```

## Creating Custom Schemas

### Schema DSL Syntax

```
define SchemaName {
    field1: Type, constraint1, constraint2, ...,
    field2: Type, constraint1, constraint2, ...,
    ...
}
```

### Supported Types
- `String` — Text data
- `Integer` — Whole numbers
- `Float` — Decimal numbers
- `Boolean` — True/False values

### Supported Constraints
- `required` — Field must be present (default: optional)
- `optional` — Field is optional
- `Range(min, max)` — For numeric types (e.g., `Range(1, 100)`)
- `Pattern("regex")` — Regex validation for strings (e.g., `Pattern("^[a-z]+$")`)
- `Enum("val1", "val2", ...)` — Whitelist of allowed values

### Example: Product Schema

Create `product.schema`:
```
define ProductSchema {
    id: Integer, required,
    name: String, required,
    price: Float, Range(0.01, 999999.99), required,
    category: String, Enum("electronics", "books", "clothing"), required,
    description: String, optional,
    inStock: Boolean, optional
}
```

Compile and use:
```bash
python3 main.py compile product.schema --listing --ir
python3 main.py validate output/ProductSchemaValidator.py \
  --data '{"id": 1, "name": "Laptop", "price": 999.99, "category": "electronics"}'
```

## Compilation Phases

```
Input (.schema file)
    ↓
Lexer (compiler/lexer.py)
    ↓ Tokenizes input
    ↓ Output: .lst file (token listing)
    ↓
Parser (compiler/parser.py)
    ↓ Builds Abstract Syntax Tree (AST)
    ↓ Error recovery for malformed input
    ↓
Semantic Analyzer (compiler/semantic.py)
    ↓ Type checking and validation
    ↓ Converts AST to Intermediate Representation (IR)
    ↓ Output: _ir.json file
    ↓
Code Generator (compiler/codegen.py)
    ↓ Uses Jinja2 template (templates/validator.py.jinja)
    ↓ Generates Python validator class
    ↓ Output: Python validator file
    ↓
Runtime (runtime/)
    ↓ Validates data against generated validator
    ↓ Provides smart remediation suggestions
    ↓
Output (Text or JSON report)
```

## Usage Examples

### Example 1: Validate Valid Data
```bash
python3 main.py validate output/UserSchemaValidator.py \
  --data '{"username": "bob", "age": 25, "email": "bob@example.com", "role": "viewer"}'
```

### Example 2: Get Smart Suggestions (JSON Output)
```bash
python3 main.py validate output/UserSchemaValidator.py \
  --data '{"username": "", "age": 200, "email": "bad", "role": "edtor"}' --json
```

### Example 3: Compile with Intermediate Representation
```bash
python3 main.py compile examples/user.schema --listing --ir
# Generates:
# - examples/user.lst (token listing)
# - output/UserSchema_ir.json (intermediate representation)
# - output/UserSchemaValidator.py (compiled validator)
```

## Troubleshooting

### Issue: Command not found: `python3`
**Solution:** Ensure Python 3.8+ is installed. On macOS, use `python3 -V` to check version.

### Issue: ModuleNotFoundError: `ply` not found
**Solution:** Activate the virtual environment and install dependencies:
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### Issue: Schema file not found
**Solution:** Ensure the `.schema` file path is correct and relative to the project root:
```bash
# Correct:
python3 main.py compile examples/user.schema

# Incorrect:
python3 main.py compile user.schema
```

### Issue: Validation output not generated
**Solution:** Check if the schema compiled successfully first:
```bash
python3 main.py compile examples/user.schema --ir
```
Then validate using the output file:
```bash
python3 main.py validate output/UserSchemaValidator.py --data '{...}'
```

### Issue: Tests failing
**Solution:** Install test dependencies and run tests:
```bash
pip install -r requirements.txt
python3 -m pytest tests/ -v
```

## Contributing

Contributions are welcome! To contribute:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make your changes and add tests
4. Run tests: `python3 -m pytest tests/ -v`
5. Commit changes: `git commit -am 'Add your feature'`
6. Push to branch: `git push origin feature/your-feature`
7. Create a Pull Request

## License

This project is open source and available under the MIT License.

## Support

For issues, questions, or suggestions, please open an [issue](https://github.com/YOUR_USERNAME/Data-Validator/issues) on GitHub.

---

**Happy validating! 🚀**
