# Glyphx Programming Language

A complete compiler and interpreter implementation for the **Glyphx** programming language, written in Python. This project demonstrates the full compilation pipeline from source code to execution, including lexical analysis, parsing, semantic analysis, intermediate code generation, optimization, and virtual machine execution.

## Features

- **Lexical Analysis**: Tokenizes source code with support for numbers, strings, keywords, and operators
- **Parsing**: Builds an Abstract Syntax Tree (AST) from tokens
- **Semantic Analysis**: Type checking, symbol table management, and error detection
- **Intermediate Representation (IR)**: Generates low-level instructions for execution
- **Code Optimization**: Constant folding and dead code elimination
- **Virtual Machine**: Executes IR code with proper stack frame management

## Language Syntax

### Variables

```glyphx
make number x :: 10
flow y :: "Hello"
```

- `make number` - Declares a typed number variable
- `flow` - Declares an untyped variable (can hold any value)

### Functions (Actions)

```glyphx
action square(n)
    give n * n
end
```



Functions are defined using the `action` keyword and return values using `give`.

### Control Flow

**Conditional Statements:**
```glyphx
when x > 5
    show "Greater than 5"
otherwise
    show "Less than or equal to 5"
end
```

**Loops:**
```glyphx
# Repeat while condition is true
repeat x < 10
    show x
    x :: x + 1
end

# Repeat a fixed number of times
repeat 5 times
    show "Hello"
end
```

**Labels and Jumps:**
```glyphx
start:
    show "Loop"
    jump to start when x < 10
```

### Output

```glyphx
show "Hello, World!"
show 42
show variable_name
```

### Operators

- Arithmetic: `+`, `-`, `*`, `/`
- Comparison: `==`, `!=`, `<`, `>`, `<=`, `>=`
- Assignment: `::`

### Comments

```glyphx
# This is a comment
```

## Installation

### Requirements

- Python 3.6 or higher
- No external dependencies (uses only Python standard library)

### Setup

1. Clone or download this repository
2. Ensure Python 3 is installed on your system
3. No additional installation required!

## Usage

### Running a Glyphx Program

```bash
python glyphx.py <filename.gx>
```

### Example

Create a file `hello.gx`:
```glyphx
show "Hello, World!"
```

Run it:
```bash
python glyphx.py hello.gx
```

Output:
```
Hello, World!
```

### Advanced Example

```glyphx
action factorial(n)
    when n <= 1
        give 1
    otherwise
        give n * factorial(n - 1)
    end
end

show factorial(5)
```

## Project Structure

```
CompleteGlyphx/
├── glyphx.py          # Main compiler/interpreter implementation
├── test1.gx          # Test file 1
├── test2.gx          # Test file 2
├── ...
└── README.md         # This file
```

## Architecture

The compiler follows a traditional multi-stage pipeline:

1. **Lexer** (`lex()`): Converts source code into tokens
2. **Parser** (`Parser`): Builds an AST from tokens
3. **Semantic Analyzer** (`SemanticAnalyzer`): Performs type checking and builds symbol tables
4. **IR Generator** (`IRGen`): Converts AST to intermediate representation
5. **Optimizer** (`optimize_ir()`): Optimizes the IR code
6. **Virtual Machine** (`VM`): Executes the optimized IR

## Test Files

The project includes multiple test files (`test1.gx` through `test11.gx`) demonstrating various language features:

- `test1.gx`: Basic functions and conditionals
- `test2.gx`: Variable declarations
- `test3.gx`: Nested function calls
- `test4.gx`: Loops and iterations
- `test5.gx`: String handling
- And more...

Run any test file:
```bash
python glyphx.py test1.gx
```

## Language Features

### Supported Data Types
- **Numbers**: Integers and floating-point numbers
- **Strings**: Double-quoted strings with escape sequences
- **Booleans**: Result of comparison operations

### Supported Operations
- Arithmetic operations (addition, subtraction, multiplication, division)
- Comparison operations (equality, inequality, less than, greater than, etc.)
- Unary operations (negation)
- Function calls with parameters
- Variable assignment and declaration

### Control Structures
- Conditional statements (`when`/`otherwise`)
- Loops (`repeat` with condition or fixed count)
- Labels and conditional jumps
- Function definitions and calls

## Error Handling

The compiler provides detailed error messages for:
- **Lexical errors**: Invalid characters or tokens
- **Syntax errors**: Malformed program structure
- **Semantic errors**: Undeclared variables, type mismatches, duplicate definitions
- **Runtime errors**: Division by zero, undefined variables, etc.

## Limitations

- Limited type system (primarily numbers)
- No arrays or data structures
- No file I/O operations
- No standard library functions
- Basic optimization (constant folding only)

## Future Enhancements

Potential improvements:
- Enhanced type system
- Arrays and data structures
- Standard library
- More optimization passes
- Better error messages with line numbers
- Interactive REPL mode

## Contributing

This is an educational project demonstrating compiler construction principles. Feel free to experiment and extend the language!

## License

This project is provided as-is for educational purposes.

## Author

Created as part of a compiler construction course project.

---

**Note**: This is a complete, working compiler and interpreter implementation. All components from lexing to execution are implemented from scratch in Python.

