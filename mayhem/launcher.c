/* launcher.c — a tiny ELF that exec()s an dockerfile_parse Python script, forwarding argv.
 *
 * Mayhem requires every target cmd: to be an ELF binary (it rejects a script/shebang wrapper).
 * dockerfile_parse is pure Python, so its Atheris harnesses are .py files; this shim is the ELF Mayhem
 * launches. It puts the source tree (SRC_ROOT, /mayhem) first on PYTHONPATH, so the harness imports
 * the checked-out dockerfile_parse (what a PATCH edits), not an installed copy, then execs
 * python3 <PY_SCRIPT> <args...>; libFuzzer/Atheris flags pass straight through and the Python
 * process IS the libFuzzer target.
 *
 * Built with $DEBUG_FLAGS (DWARF <= 3, SPEC 6.2 item 10) and dynamically linked so the verify-repo
 * sabotage oracle's LD_PRELOAD constructor can neuter it.
 */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#ifndef PY_SCRIPT
#error "build with -DPY_SCRIPT=\"/path/to/script.py\""
#endif
#ifndef SRC_ROOT
#define SRC_ROOT "/mayhem"
#endif

int main(int argc, char **argv) {
    const char *old = getenv("PYTHONPATH");
    char buf[4096];
    if (old && *old)
        snprintf(buf, sizeof buf, "%s:%s", SRC_ROOT, old);
    else
        snprintf(buf, sizeof buf, "%s", SRC_ROOT);
    setenv("PYTHONPATH", buf, 1);

    char **nv = (char **)malloc((size_t)(argc + 2) * sizeof(char *));
    if (!nv) return 1;
    nv[0] = (char *)"python3";
    nv[1] = (char *)PY_SCRIPT;
    for (int i = 1; i < argc; i++) nv[i + 1] = argv[i];
    nv[argc + 1] = NULL;
    execvp("python3", nv);
    perror("execvp python3");
    return 127;
}
