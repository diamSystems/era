> **Archived planning note.** Written before the syntax change and the 1.0 reorganisation. Code samples here are not checked and may not compile. For current documentation see [../README.md](../README.md).

# Era Language TODO

Quick checklist of next features to implement.

## 🔴 Critical (Do First)

- [x] **Type Checking** ✅ COMPLETED!
  - [x] Build symbol table
  - [x] Track variable types
  - [x] Detect type mismatches
  - [x] Report errors before compilation

- [x] **Multi-File Support** ✅ COMPLETED!
  - [x] Parse `use ModuleName` statements
  - [x] Resolve module dependencies
  - [x] Compile multiple .era files
  - [x] Handle import order

## 🟡 High Priority

- [x] **Arrays** ✅ COMPLETED!
  - [x] Fixed-size arrays: `int arr[10]`
  - [x] Array indexing: `arr[0]`
  - [x] Array literals: `[1, 2, 3]`

- [ ] **Lists**
  - [ ] Dynamic lists: `list[int]`
  - [ ] List methods: `append()`, `get()`, `length()`
  - [ ] For-each: `for item in list { }`

- [ ] **Structs**
  - [ ] `struct` keyword
  - [ ] Member access: `person.name`
  - [ ] Struct literals

- [ ] **Standard Library**
  - [ ] Math functions
  - [ ] String methods
  - [ ] File system functions
  - [ ] JSON support

## 🟢 Medium Priority

- [ ] **Better Errors**
  - [ ] Show code context
  - [ ] Suggest fixes
  - [ ] Add warnings

- [ ] **IDE Support**
  - [ ] Language Server Protocol
  - [ ] Autocomplete
  - [ ] Go to definition

- [ ] **Testing**
  - [ ] `test` keyword
  - [ ] Assertion functions
  - [ ] Test runner

## 💡 Nice to Have

- [ ] String interpolation: `"Hello ${name}"`
- [ ] Type inference: `let x = 5`
- [ ] Lambda functions
- [ ] Package manager
- [ ] Enums
- [ ] Optimizations

## ✅ Completed

- [x] Basic lexer/parser
- [x] C transpilation
- [x] Functions (tracks)
- [x] Variables and types
- [x] Control flow (if/while/for)
- [x] Format strings
- [x] String concatenation
- [x] User input
- [x] File I/O
- [x] Type conversion (parseInt, parseDouble)
- [x] **Type checking with symbol table** ⭐
- [x] Type error detection and reporting
- [x] Function signature validation
- [x] Expression type inference
- [x] **Multi-file module system** ⭐
- [x] Module resolution and loading
- [x] Dependency tracking
- [x] Topological sort for compile order
- [x] **Fixed-size arrays** ⭐
- [x] Array declarations and literals
- [x] Array indexing and element assignment
- [x] Type checking for arrays
- [x] **Garbage Collector** ⭐
- [x] Mark-and-sweep GC implementation
- [x] Automatic memory management
- [x] GC statistics and manual collection
- [x] **Structs** ⭐ NEW!
- [x] Struct definitions with typed fields
- [x] Struct field access and assignment
- [x] Nested structs
- [x] Type checking for struct operations

---

**Focus:** Type checking ✅, multi-file ✅, arrays ✅, GC ✅, and structs ✅ are DONE! Next: Constructors & Methods!
