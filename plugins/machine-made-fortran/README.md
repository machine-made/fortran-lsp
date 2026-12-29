# Fortran (gfortran checks)

A Fortran skill for Claude. With it, Claude:

- compile-checks every Fortran edit with gfortran, including the files that use a module
  it changed;
- debugs runtime errors with gfortran's checking flags;
- writes modern Fortran: `implicit none`, `iso_fortran_env` kinds, `intent` on every
  argument, modules instead of COMMON blocks. In existing files it keeps the style that
  is there.

It works in Claude Code, Cowork and Claude apps on the web, desktop and mobile.

## Examples

- "Fix the compile errors in `src/solver.f90`."
- "This program prints NaN after 200 steps. Find out why."
- "Port this fixed-form subroutine to a module with explicit interfaces."

## What you need

The compile checks need gfortran wherever Claude runs the code: on your computer in
Claude Code and Cowork, and in the code-execution sandbox in Claude apps.
[fortran-lang.org](https://fortran-lang.org/learn/os_setup/install_gfortran/) explains
how to install it. When gfortran is missing, Claude asks before installing it. Without
it, the skill still applies its conventions and reviews the code by reading it, and the
answer starts with "Not compile-checked".

## What it runs

The plugin contains instructions only: no scripts, hooks or servers. The instructions
tell Claude to run `gfortran -fsyntax-only -Wall` on your files. Module files go to a
temporary folder, so the check writes nothing into your project. For runtime bugs, Claude
builds your program with debugging flags and runs it. When your project has its own
build (fpm, CMake, make), Claude finishes with that build and your tests.

If your project has a `.fortls` file, Claude uses its preprocessor definitions, include
folders and excluded paths for the check.

## Privacy

The plugin collects no data and sends nothing over the network. The only download is the
one you approve: installing gfortran from your package manager.

## Full version

[machine-made/fortran-lsp](https://github.com/machine-made/fortran-lsp) has a larger
plugin for Claude Code. It adds the fortls language server (go to definition, find
references, hover) and a check script that finds the module order by itself. Install one
of the two, not both.

## Support

Report problems at <https://github.com/machine-made/fortran-lsp/issues>.

gfortran is developed by the [GCC project](https://gcc.gnu.org/). This plugin uses it as
installed and is not affiliated with the project.
