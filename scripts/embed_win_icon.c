/*
 * embed_win_icon.c - Embeds a multi-resolution .ico directly into a Windows PE (.exe)
 * using official Win32 BeginUpdateResourceW / UpdateResourceW / EndUpdateResourceW,
 * and verifies embedded icons with ExtractIconExW (--check).
 */
#include <windows.h>
#include <shellapi.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#pragma pack(push, 1)
typedef struct {
    uint16_t reserved;
    uint16_t type;
    uint16_t count;
} IcoHeader;

typedef struct {
    uint8_t  width;
    uint8_t  height;
    uint8_t  color_count;
    uint8_t  reserved;
    uint16_t planes;
    uint16_t bit_count;
    uint32_t bytes_in_res;
    uint32_t image_offset;
} IcoDirEntry;

typedef struct {
    uint8_t  width;
    uint8_t  height;
    uint8_t  color_count;
    uint8_t  reserved;
    uint16_t planes;
    uint16_t bit_count;
    uint32_t bytes_in_res;
    uint16_t id;
} GrpIconDirEntry;
#pragma pack(pop)

static wchar_t* to_wide(const char* s) {
    int n = MultiByteToWideChar(CP_UTF8, 0, s, -1, NULL, 0);
    if (n <= 0) return NULL;
    wchar_t* w = (wchar_t*)malloc((size_t)n * sizeof(wchar_t));
    if (w) MultiByteToWideChar(CP_UTF8, 0, s, -1, w, n);
    return w;
}

static int patch_pe_gui_subsystem(const char* path) {
    FILE* f = fopen(path, "r+b");
    if (!f) return 0;
    uint8_t dos[64];
    if (fread(dos, 1, 64, f) != 64 || dos[0] != 'M' || dos[1] != 'Z') { fclose(f); return 0; }
    uint32_t pe_off = (uint32_t)dos[60] | ((uint32_t)dos[61] << 8) | ((uint32_t)dos[62] << 16) | ((uint32_t)dos[63] << 24);
    if (fseek(f, (long)pe_off, SEEK_SET) != 0) { fclose(f); return 0; }
    uint8_t sig[4];
    if (fread(sig, 1, 4, f) != 4 || sig[0] != 'P' || sig[1] != 'E' || sig[2] != 0 || sig[3] != 0) { fclose(f); return 0; }
    /* Optional header starts at pe_off + 24; Subsystem (WORD) is at optional header offset 68. */
    long sub_off = (long)pe_off + 24 + 68;
    if (fseek(f, sub_off, SEEK_SET) != 0) { fclose(f); return 0; }
    uint16_t gui_sub = 2; /* IMAGE_SUBSYSTEM_WINDOWS_GUI */
    int ok = (fwrite(&gui_sub, 1, 2, f) == 2);
    fclose(f);
    return ok;
}

int main(int argc, char** argv) {
    if (argc == 3 && strcmp(argv[1], "--check") == 0) {
        wchar_t* wexe = to_wide(argv[2]);
        if (!wexe) return 2;
        UINT cnt = ExtractIconExW(wexe, -1, NULL, NULL, 0);
        HICON big = NULL, sml = NULL;
        UINT got = ExtractIconExW(wexe, 0, &big, &sml, 1);
        if (big) DestroyIcon(big);
        if (sml) DestroyIcon(sml);
        free(wexe);
        printf("embedded_icons=%u extracted=%u\n", cnt, got);
        return (cnt >= 1 && got >= 1) ? 0 : 1;
    }
    if (argc != 3 && argc != 4) {
        fprintf(stderr, "Usage: %s <target.exe> <icon.ico> [app.manifest]\n       %s --check <target.exe>\n", argv[0], argv[0]);
        return 2;
    }
    FILE* f = fopen(argv[2], "rb");
    if (!f) { fprintf(stderr, "cannot open ico: %s\n", argv[2]); return 3; }
    fseek(f, 0, SEEK_END);
    long fsz = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (fsz < (long)sizeof(IcoHeader)) { fclose(f); return 4; }
    uint8_t* buf = (uint8_t*)malloc((size_t)fsz);
    if (!buf || fread(buf, 1, (size_t)fsz, f) != (size_t)fsz) { fclose(f); free(buf); return 5; }
    fclose(f);

    IcoHeader* hdr = (IcoHeader*)buf;
    if (hdr->reserved != 0 || hdr->type != 1 || hdr->count == 0 || hdr->count > 32) {
        fprintf(stderr, "invalid ico header\n");
        free(buf);
        return 6;
    }
    IcoDirEntry* entries = (IcoDirEntry*)(buf + sizeof(IcoHeader));

    wchar_t* wexe = to_wide(argv[1]);
    if (!wexe) { free(buf); return 7; }
    HANDLE hRes = BeginUpdateResourceW(wexe, FALSE);
    free(wexe);
    if (!hRes) {
        fprintf(stderr, "BeginUpdateResourceW failed (%lu)\n", (unsigned long)GetLastError());
        free(buf);
        return 8;
    }

    size_t grp_sz = sizeof(IcoHeader) + (size_t)hdr->count * sizeof(GrpIconDirEntry);
    uint8_t* grp = (uint8_t*)calloc(1, grp_sz);
    IcoHeader* ghdr = (IcoHeader*)grp;
    ghdr->reserved = 0;
    ghdr->type = 1;
    ghdr->count = hdr->count;
    GrpIconDirEntry* gentries = (GrpIconDirEntry*)(grp + sizeof(IcoHeader));

    for (uint16_t i = 0; i < hdr->count; i++) {
        IcoDirEntry* e = &entries[i];
        if ((long)(e->image_offset + e->bytes_in_res) > fsz) {
            EndUpdateResourceW(hRes, TRUE);
            free(grp); free(buf);
            return 9;
        }
        uint16_t res_id = (uint16_t)(i + 1);
        if (!UpdateResourceW(hRes, MAKEINTRESOURCEW(3) /* RT_ICON */, MAKEINTRESOURCEW(res_id),
                             MAKELANGID(LANG_NEUTRAL, SUBLANG_NEUTRAL),
                             buf + e->image_offset, e->bytes_in_res)) {
            fprintf(stderr, "UpdateResourceW(RT_ICON %u) failed\n", res_id);
            EndUpdateResourceW(hRes, TRUE);
            free(grp); free(buf);
            return 10;
        }
        gentries[i].width = e->width;
        gentries[i].height = e->height;
        gentries[i].color_count = e->color_count;
        gentries[i].reserved = 0;
        gentries[i].planes = e->planes ? e->planes : 1;
        gentries[i].bit_count = e->bit_count ? e->bit_count : 32;
        gentries[i].bytes_in_res = e->bytes_in_res;
        gentries[i].id = res_id;
    }

    if (!UpdateResourceW(hRes, MAKEINTRESOURCEW(14) /* RT_GROUP_ICON */, MAKEINTRESOURCEW(1),
                         MAKELANGID(LANG_NEUTRAL, SUBLANG_NEUTRAL),
                         grp, (DWORD)grp_sz)) {
        fprintf(stderr, "UpdateResourceW(RT_GROUP_ICON) failed\n");
        EndUpdateResourceW(hRes, TRUE);
        free(grp); free(buf);
        return 11;
    }

    int embedded_manifest = 0;
    if (argc == 4 && argv[3][0]) {
        FILE* mf = fopen(argv[3], "rb");
        if (mf) {
            fseek(mf, 0, SEEK_END);
            long msz = ftell(mf);
            fseek(mf, 0, SEEK_SET);
            if (msz > 0 && msz < 65536) {
                uint8_t* mbuf = (uint8_t*)malloc((size_t)msz);
                if (mbuf && fread(mbuf, 1, (size_t)msz, mf) == (size_t)msz) {
                    if (UpdateResourceW(hRes, MAKEINTRESOURCEW(24) /* RT_MANIFEST */, MAKEINTRESOURCEW(1),
                                        MAKELANGID(LANG_NEUTRAL, SUBLANG_NEUTRAL), mbuf, (DWORD)msz)) {
                        embedded_manifest = 1;
                    }
                }
                free(mbuf);
            }
            fclose(mf);
        }
    }

    if (!EndUpdateResourceW(hRes, FALSE)) {
        fprintf(stderr, "EndUpdateResourceW failed (%lu)\n", (unsigned long)GetLastError());
        free(grp); free(buf);
        return 12;
    }
    uint16_t icount = hdr->count;
    free(grp);
    free(buf);
    int gui_ok = patch_pe_gui_subsystem(argv[1]);
    printf("embedded %u icon sizes%s%s into %s\n", (unsigned)icount,
           embedded_manifest ? " + asInvoker manifest" : "",
           gui_ok ? " + GUI subsystem" : "",
           argv[1]);
    return 0;
}
