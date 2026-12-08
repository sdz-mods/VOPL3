/* Optional SBEMUL PCM scheduling workaround, independent of VOPL3 routing.
 * Win98-compatible Win32 console utility. No CryptoAPI/SHA-256 dependency.
 * Full-image SHA-256 gate ignores ONLY recognized port routing and PE checksum.
 * PCM_DATA.H contains a reversible delta, never a complete Microsoft driver.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>
#include "PCM_DATA.H"

/* SHA-256, expressed using 32-bit Windows DWORDs. */
static DWORD rotr(DWORD x, unsigned n)
{
    return (x >> n) | (x << (32 - n));
}

static const DWORD k[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4,
    0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe,
    0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f,
    0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
    0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc,
    0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b,
    0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116,
    0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
    0xc67178f2};

static void sha256(const BYTE *data, DWORD len, BYTE out[32])
{
    DWORD h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                  0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    DWORD w[64];
    DWORD a, b, c, d, e, f, g, z;
    DWORD t1, t2;
    DWORD off, n, j, bits = len * 8;
    BYTE block[64];

    for (off = 0; off < ((len + 9 + 63) & ~63UL); off += 64) {
        /* Copy this block, then append SHA-256 padding and the bit length. */
        memset(block, 0, 64);
        for (j = 0; j < 64; j++) {
            if (off + j < len) {
                block[j] = data[off + j];
            } else if (off + j == len) {
                block[j] = 0x80;
            }
        }
        if (off + 64 == ((len + 9 + 63) & ~63UL)) {
            for (j = 0; j < 4; j++) {
                block[63 - j] = (BYTE)(bits >> (8 * j));
            }
        }
        /* Decode big-endian words and expand the 64-word message schedule. */
        for (j = 0; j < 16; j++) {
            w[j] = ((DWORD)block[4 * j] << 24) | ((DWORD)block[4 * j + 1] << 16) |
                   ((DWORD)block[4 * j + 2] << 8) | block[4 * j + 3];
        }
        for (j = 16; j < 64; j++) {
            w[j] = w[j - 16] +
                   (rotr(w[j - 15], 7) ^ rotr(w[j - 15], 18) ^ (w[j - 15] >> 3)) +
                   w[j - 7] +
                   (rotr(w[j - 2], 17) ^ rotr(w[j - 2], 19) ^ (w[j - 2] >> 10));
        }

        /* Initialize the working state for the compression rounds. */
        a = h[0];
        b = h[1];
        c = h[2];
        d = h[3];
        e = h[4];
        f = h[5];
        g = h[6];
        z = h[7];

        for (n = 0; n < 64; n++) {
            t1 = z + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) +
                 k[n] + w[n];
            t2 = (rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) +
                 ((a & b) ^ (a & c) ^ (b & c));
            z = g;
            g = f;
            f = e;
            e = d + t1;
            d = c;
            c = b;
            b = a;
            a = t1 + t2;
        }

        /* Accumulate this block into the digest state. */
        h[0] += a;
        h[1] += b;
        h[2] += c;
        h[3] += d;
        h[4] += e;
        h[5] += f;
        h[6] += g;
        h[7] += z;
    }

    for (j = 0; j < 32; j++) {
        out[j] = (BYTE)(h[j / 4] >> (24 - 8 * (j % 4)));
    }
}

static const BYTE fm[16] = {0x88, 3, 0, 0, 0x89, 3, 0, 0, 0x8a, 3, 0, 0, 0x8b, 3, 0, 0};
static const BYTE fm_moved[16] = {0xa0, 2, 0, 0, 0xa1, 2, 0, 0,
                                  0xa2, 2, 0, 0, 0xa3, 2, 0, 0};
static const BYTE mi[8] = {0x30, 3, 0, 0, 0x31, 3, 0, 0};
static const BYTE mi_moved[8] = {0xa4, 2, 0, 0, 0xa5, 2, 0, 0};

/* Return 0=recognized unpatched, 1=PCM v1, -1=unknown. Restore bytes after hash. */
static int identify(BYTE *d, DWORD len)
{
    BYTE ports[24], checksum[4], digest[32];
    if (len != PCM_BASE_SIZE && len != PCM_SIZE) {
        return -1;
    }
    if (memcmp(d + 0x12a0, fm, 16) && memcmp(d + 0x12a0, fm_moved, 16)) {
        return -1;
    }
    if (memcmp(d + 0x12b0, mi, 8) && memcmp(d + 0x12b0, mi_moved, 8)) {
        return -1;
    }
    memcpy(ports, d + 0x12a0, 24);
    memcpy(checksum, d + 216, 4);
    memcpy(d + 0x12a0, fm, 16);
    memcpy(d + 0x12b0, mi, 8);
    memset(d + 216, 0, 4);
    sha256(d, len, digest);
    memcpy(d + 0x12a0, ports, 24);
    memcpy(d + 216, checksum, 4);
    if (len == PCM_BASE_SIZE && !memcmp(digest, pcm_base_sha, 32)) {
        return 0;
    }
    if (len == PCM_SIZE && !memcmp(digest, pcm_sha, 32)) {
        return 1;
    }
    return -1;
}

static void checksum(BYTE *d, DWORD len)
{
    DWORD sum = 0, i;
    memset(d + 216, 0, 4);
    for (i = 0; i < len; i += 2) {
        sum += d[i] + (i + 1 < len ? (DWORD)d[i + 1] << 8 : 0);
        sum = (sum & 65535) + (sum >> 16);
    }
    sum = (sum & 65535) + (sum >> 16);
    sum = (sum & 65535) + (sum >> 16);
    sum += len;
    for (i = 0; i < 4; i++) {
        d[216 + i] = (BYTE)(sum >> (8 * i));
    }
}

static int exists(const char *p)
{
    return GetFileAttributesA(p) != INVALID_FILE_ATTRIBUTES;
}
static int write_new(const char *path, const BYTE *d, DWORD len)
{
    HANDLE h;
    DWORD written = 0;
    int ok;
    h = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL,
                    NULL);
    if (h == INVALID_HANDLE_VALUE) {
        return 0;
    }
    ok = WriteFile(h, d, len, &written, NULL) && written == len;
    if (ok) {
        ok = FlushFileBuffers(h);
    }
    if (!CloseHandle(h)) {
        ok = 0;
    }
    if (!ok) {
        DeleteFileA(path);
    }
    return ok;
}

int main(int argc, char **argv)
{
    const char *path, *mode;
    FILE *f;
    BYTE *d, *original;
    long size;
    DWORD len, outlen, i;
    int state, want;
    char temp[MAX_PATH], save[MAX_PATH], backup[MAX_PATH];
    if (argc != 3 || (strcmp(argv[2], "on") && strcmp(argv[2], "off") &&
                      strcmp(argv[2], "status"))) {
        puts("Optional experimental SBEMUL PCM workaround (not required by VOPL3).\n"
             "Usage: SBPCM.EXE path-to-SBEMUL.SYS on|off|status\n"
             "on: enable; off: remove only this PCM patch; status: read only.\n"
             "Exact supported 4.10.2222 image only; FM/MIDI routing is preserved.\n"
             "Close DOS games first. Restart Windows after a change.");
        return 1;
    }
    path = argv[1];
    mode = argv[2];
    if (strlen(path) > MAX_PATH - 20) {
        puts("ERROR: path too long.");
        return 1;
    }
    f = fopen(path, "rb");
    if (!f) {
        puts("ERROR: cannot open driver.");
        return 2;
    }
    if (fseek(f, 0, SEEK_END) || (size = ftell(f)) < 0 || fseek(f, 0, SEEK_SET)) {
        fclose(f);
        return 2;
    }
    if (size != PCM_BASE_SIZE && size != PCM_SIZE) {
        fclose(f);
        puts("Unsupported SBEMUL image; file unchanged.");
        return 3;
    }
    len = (DWORD)size;
    d = (BYTE *)calloc(1, PCM_SIZE);
    original = (BYTE *)malloc(len);
    if (!d || !original) {
        fclose(f);
        free(d);
        free(original);
        return 2;
    }
    if (fread(d, 1, len, f) != len) {
        fclose(f);
        free(d);
        free(original);
        return 2;
    }
    fclose(f);
    memcpy(original, d, len);
    state = identify(d, len);
    if (state < 0) {
        puts("Unsupported/modified SBEMUL image; file unchanged.\n"
             "Only the exact tested 4.10.2222 build, VOPL3 ports and checksum changes\n"
             "are accepted. 4.10.2223, SB16 and older experimental patches are not.");
        free(d);
        free(original);
        return 3;
    }
    printf("PCM workaround v1: %s\n", state ? "enabled" : "disabled");
    want = !strcmp(mode, "on");
    if (!strcmp(mode, "status") || want == state) {
        puts("No change.");
        free(d);
        free(original);
        return 0;
    }
    outlen = want ? PCM_SIZE : PCM_BASE_SIZE;
    for (i = 0; i < sizeof(pcm_edits) / sizeof(pcm_edits[0]); i++) {
        memcpy(d + pcm_edits[i].at,
               want ? pcm_edits[i].new_data : pcm_edits[i].old_data, pcm_edits[i].size);
    }
    if (want) {
        memcpy(d + PCM_BASE_SIZE, pcm_tail, sizeof(pcm_tail));
    }
    checksum(d, outlen);
    if (identify(d, outlen) != want) {
        puts("ERROR: generated image validation failed; unchanged.");
        free(d);
        free(original);
        return 4;
    }
    strcpy(temp, path);
    strcat(temp, ".pcm-new");
    strcpy(save, path);
    strcat(save, ".pcm-old");
    strcpy(backup, path);
    strcat(backup, ".pcm-backup");
    if (exists(temp) || exists(save)) {
        puts("ERROR: .pcm-new or .pcm-old exists; inspect/recover it before retrying.\n"
             "The driver was not changed by this invocation.");
        free(d);
        free(original);
        return 5;
    }
    if (exists(backup) && (GetFileAttributesA(backup) & FILE_ATTRIBUTE_DIRECTORY)) {
        puts("ERROR: .pcm-backup is a directory; driver unchanged.");
        free(d);
        free(original);
        return 5;
    }
    /* Never overwrite the first pre-change backup or SBPATCH's .orig file. */
    if (!exists(backup) && !write_new(backup, original, len)) {
        puts("ERROR: cannot save pre-change .pcm-backup; driver unchanged.");
        free(d);
        free(original);
        return 5;
    }
    free(original);
    if (!write_new(temp, d, outlen)) {
        puts("ERROR: cannot write staged driver; original unchanged.");
        free(d);
        return 5;
    }
    free(d);
    /* Win98 has no ReplaceFile. Same-directory renames retain the old file
     * until replacement succeeds. A crash may require recovery from .pcm-old. */
    if (!MoveFileA(path, save)) {
        DeleteFileA(temp);
        puts("ERROR: cannot rename driver (in use/read-only?). Original unchanged.");
        return 5;
    }
    if (!MoveFileA(temp, path)) {
        if (MoveFileA(save, path)) {
            DeleteFileA(temp);
            puts("ERROR: install failed; original restored.");
        } else {
            puts("ERROR: recover driver from .pcm-old before rebooting!");
        }
        return 5;
    }
    if (!DeleteFileA(save)) {
        puts("WARNING: old file remains as .pcm-old; preserve/check it before "
             "retrying.");
    }
    printf("SUCCESS: PCM workaround %s. FM/MIDI routing preserved. Restart Windows.\n",
           want ? "enabled" : "disabled");
    return 0;
}
