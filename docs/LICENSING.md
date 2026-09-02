# Licensing and provenance

This repository is derived from SuperTuxKart and retains its Git history and copyright notices. The program remains licensed under the GNU General Public License, version 3 or any later version, as stated in `COPYING` and the upstream source headers.

Removing files from the current server tree does not remove their copyright or
license history: the unmodified upstream commits remain reachable in Git.

The separate `stk-assets` checkout contains works under multiple licenses, primarily GPL-2.0-or-later and CC-BY-SA variants. Its root `licenses.txt` file is the authoritative per-file inventory. The asset assembler copies that inventory and nested license files into every generated runtime data package.

When distributing a binary or container:

1. include `COPYING` and all generated asset license/attribution files;
2. provide the complete corresponding source for this derivative, including build scripts and local modifications, under the GPL terms;
3. preserve copyright, authorship, and license notices;
4. publish modifications under GPL-3.0-or-later where they form part of the covered program;
5. review the exact asset entries being distributed rather than assuming a single license covers all assets.

This document records the project's compliance policy; it is not legal advice.
