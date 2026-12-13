/* Original synthetic test input; contains no HP data and never prints. */
#include <cups/raster.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
    int pages = argc > 1 ? atoi(argv[1]) : 1;
    unsigned compression = argc > 2 ? (unsigned)atoi(argv[2]) : 401;
    unsigned copies = argc > 3 ? (unsigned)atoi(argv[3]) : 1;
    if (pages < 1 || pages > 10) return 1;
    cups_raster_t *ras = cupsRasterOpen(STDOUT_FILENO, CUPS_RASTER_WRITE);
    cups_page_header2_t h;
    memset(&h, 0, sizeof(h));
    h.HWResolution[0] = h.HWResolution[1] = 600;
    h.PageSize[0] = 595; h.PageSize[1] = 842;
    h.cupsWidth = 128; h.cupsHeight = 120; h.cupsBytesPerLine = 128;
    h.cupsBitsPerColor = h.cupsBitsPerPixel = 8; h.cupsColorSpace = CUPS_CSPACE_W;
    h.cupsCompression = compression; h.NumCopies = copies;
    unsigned char line[128];
    for (int p = 0; p < pages; p++) {
        if (!cupsRasterWriteHeader2(ras, &h)) return 1;
        for (unsigned y = 0; y < 120; y++) {
            for (unsigned x = 0; x < 128; x++) line[x] = (unsigned char)((x * 17 + y * 31 + p * 67) % 256);
            if (cupsRasterWritePixels(ras, line, 128) != 128) return 1;
        }
    }
    cupsRasterClose(ras);
    return 0;
}
