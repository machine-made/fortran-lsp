---
name: fortran
description: Write, review, port and debug Fortran code (.f90, .f, .F90 and other Fortran files, fpm, CMake or make projects) with compile checks from gfortran after every edit, runtime debugging flags, and modern Fortran conventions. Use whenever a task reads or changes Fortran source, even for a small fix.
---

# Fortran

Check every change with the compiler, not by eye. A Fortran edit is done when the
check below reports no errors.

## 1. Tools

Run `gfortran --version` before the first edit.

If gfortran is missing, **stop and ask the user before installing anything**, for
example: "gfortran isn't installed here, so I can't compile-check the code. Shall I
install it?" Never install without a yes. The package names are:

- `gfortran` on Debian, Ubuntu, conda-forge and in Claude's code sandbox
- `gcc-gfortran` on Fedora
- `gcc` in Homebrew
- `mingw-w64-ucrt-x86_64-gcc-fortran` in MSYS2

If the user says no, or the install fails, carry on by reading the code closely. Then
the **first line of your answer** must be: `Not compile-checked: gfortran is not
available here.` Never describe unchecked code as fixed, verified or compiling.

## 2. Check after every edit

First list the files to check, in this order:

1. The files that define the modules the changed files `use`, and the modules those
   files use in turn. A file comes after every file whose modules it uses. A
   `submodule (m)` comes after the file that defines module `m`. A
   `submodule (m:parent)` also comes after the file that defines submodule `parent`.
   Skip compiler modules such as `iso_fortran_env`, `iso_c_binding` and `omp_lib`.
2. The files you changed.
3. The files that use a module you changed, and its submodules. A changed interface
   breaks these files, and only checking them shows it. Search the project for the
   module name as a whole word, ignoring case. Then keep the files that name it in a
   `use` or `submodule` statement. Valid forms include `use m`, `use :: m`,
   `use, non_intrinsic :: m`, and a statement continued with `&` on the next line.

Then check them all in one command, in that order:

```bash
(mods=$(mktemp -d) && trap 'rm -rf "$mods"' EXIT && gfortran -fsyntax-only -Wall -fmax-errors=20 -J "$mods" -I "$mods" <files in module order>)
```

- Exit status 0 means no errors. The module files go to a temporary folder that the
  command deletes. Nothing is written into the project.
- `Cannot open module file` has three possible causes. A file is missing from the list,
  the order is wrong, or the file that defines the module has its own error. Fix the
  first reported error first, then check the list.
- Read `.fortls`, `.fortlsrc` or `.fortls.json` if the project root has one. Pass
  `-DNAME=value` for each entry in `pp_defs` and `-I dir` for each of `include_dirs`.
  Leave out the files under `excl_paths`.
- Add `-std=f2018` to hold the code to a standard, and `-fopenmp` for OpenMP code.
- Add `-I dir` for a folder that holds `include` files or MPI module files.

Fix every error, then run the check again until it is clean. Fix the warnings your
change caused; leave warnings in code you did not touch unless asked.

The check covers syntax, types, interfaces and module use. It does not link, so a
call to a procedure that exists nowhere shows up only at link time. When the project
has a build (`fpm.toml`, `CMakeLists.txt`, a `Makefile`), finish with that build and
the project's tests. Never say code compiles unless a check or a build ran clean.

## 3. Runtime bugs

Rebuild with the checks on, run the failing case, and read the backtrace:

```bash
gfortran -O0 -g -fcheck=all -fbacktrace -ffpe-trap=invalid,zero,overflow \
  -finit-real=snan -Wall -o debug_run <sources in module order>
```

With fpm: `fpm run --profile debug --flag "-fcheck=all -fbacktrace -ffpe-trap=invalid,zero,overflow"`.
`-fcheck=all` catches out-of-bounds indices, unallocated arrays and bad pointers;
`-ffpe-trap` stops at the first NaN, division by zero or overflow; `-finit-real=snan`
makes uninitialised reals trip it. Do not leave debug flags in the project's build.

## 4. Writing Fortran

Keep the style of a file you edit: fixed form stays fixed form, existing kinds and
naming stay. Do not reformat code you were not asked to change. In new code:

- `implicit none` in every program, module and external procedure.
- Kinds from `iso_fortran_env` (`real64`, `int32`) or the project's kind module, and
  kind suffixes on literals: `0.1_dp`, not `0.1` (single precision) or `0.1d0`.
- `intent` on every dummy argument; `pure` or `elemental` where it is true.
- Modules with `use m, only: ...` instead of COMMON, EQUIVALENCE, ENTRY and include
  files of declarations; explicit interfaces for every call.
- `allocatable` instead of `pointer` unless aliasing is needed;
  `character(len=:), allocatable` for strings of unknown length.
- A local variable initialised in its declaration (`integer :: count = 0`) is
  implicitly `save`d and keeps its value between calls. Assign it in the body instead.
- Arrays are column-major: the innermost loop runs over the first index.
- `1/2` is integer division and gives 0.
- `do concurrent` only when iterations are independent.
