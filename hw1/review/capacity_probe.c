/* Reproducer of the original cell-list capacity defect, run under AddressSanitizer.
 * It deliberately gives eight coincident atoms to a four-entry cell list.
 */
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wattributes"
#pragma GCC diagnostic ignored "-Wunused-result"
#pragma GCC diagnostic ignored "-Wunused-parameter"
#pragma GCC diagnostic ignored "-Wunused-but-set-variable"
#define main upstream_capacity_main
#include "external.c"
#undef main
#pragma GCC diagnostic pop
int main(void)
{
    mdsys_t sys = {0};
    sys.natoms = 8;
    sys.box = 8.0;
    sys.rcut = 4.0;
    sys.pos = calloc(24, sizeof *sys.pos);
    if (!sys.pos) return 2;
    updcells(&sys);
    free(sys.pos);
    free_cell_list(&sys);
    free(sys.plist);
    return 0;
}