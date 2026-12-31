#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <sys/ioctl.h>

struct erase_info_user { uint32_t start; uint32_t length; };
#define MEMERASE _IOW('M', 2, struct erase_info_user)

#define BLK 0x20000

static int do_erase(const char *dev, uint32_t off, uint32_t len) {
    int fd = open(dev, O_RDWR);
    if (fd < 0) { perror("open"); return 1; }
    uint32_t end = off + len;
    for (uint32_t a = off; a < end; a += BLK) {
        struct erase_info_user e = { a, BLK };
        if (ioctl(fd, MEMERASE, &e) < 0) {
            fprintf(stderr, "erase 0x%x failed: %s\n", a, strerror(errno));
            close(fd); return 1;
        }
    }
    close(fd);
    printf("ERASE_OK %u\n", len);
    return 0;
}

static int do_write(const char *dev, uint32_t off, const char *file) {
    FILE *f = fopen(file, "rb");
    if (!f) { perror("fopen"); return 1; }
    fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
    if (sz <= 0) { fprintf(stderr, "bad size\n"); return 1; }
    int fd = open(dev, O_RDWR);
    if (fd < 0) { perror("open"); return 1; }
    if (lseek(fd, off, SEEK_SET) != (off_t)off) { perror("lseek"); return 1; }
    unsigned char *buf = malloc(BLK);
    long done = 0; int rc = 0;
    while (done < sz) {
        size_t n = (size_t)((sz - done) > BLK ? BLK : (sz - done));
        if (fread(buf, 1, n, f) != n) { fprintf(stderr,"read file\n"); rc=1; break; }
        ssize_t w = write(fd, buf, n);
        if (w != (ssize_t)n) { fprintf(stderr, "write at %ld failed: %s\n", done, strerror(errno)); rc=1; break; }
        done += n;
        if (done % (1<<20) == 0) { printf("."); fflush(stdout); }
    }
    printf("\nWRITE_%s %ld bytes\n", rc ? "FAIL" : "OK", done);
    free(buf); close(fd); fclose(f);
    return rc;
}


static int do_verify(const char *dev, uint32_t off, const char *file) {
    FILE *f = fopen(file, "rb");
    if (!f) { perror("fopen"); return 1; }
    fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
    int fd = open(dev, O_RDONLY);
    if (fd < 0) { perror("open"); return 1; }
    if (lseek(fd, off, SEEK_SET) != (off_t)off) { perror("lseek"); return 1; }
    unsigned char *a = malloc(BLK), *b = malloc(BLK);
    long done = 0; int rc = 0;
    while (done < sz) {
        size_t n = (size_t)((sz - done) > BLK ? BLK : (sz - done));
        if (fread(a, 1, n, f) != n) { rc = 1; break; }
        ssize_t r = read(fd, b, n);
        if (r != (ssize_t)n) { fprintf(stderr, "short read at %ld (%zd)\n", done, r); rc = 1; break; }
        if (memcmp(a, b, n) != 0) {
            for (size_t i = 0; i < n; i++) if (a[i] != b[i]) {
                fprintf(stderr, "MISMATCH at offset %ld (0x%lx): file=%02x flash=%02x\n", done + (long)i, done + (long)i, a[i], b[i]);
                break;
            }
            rc = 1; break;
        }
        done += n;
        if (done % (4<<20) == 0) { printf("."); fflush(stdout); }
    }
    printf("\nVERIFY_%s %ld bytes\n", rc ? "FAIL" : "OK", done);
    free(a); free(b); close(fd); fclose(f);
    return rc;
}

int main(int argc, char **argv) {
    if (argc >= 5 && strcmp(argv[1], "erase") == 0)
        return do_erase(argv[2], (uint32_t)strtoul(argv[3], 0, 0), (uint32_t)strtoul(argv[4], 0, 0));
    if (argc >= 5 && strcmp(argv[1], "write") == 0)
        return do_write(argv[2], (uint32_t)strtoul(argv[3], 0, 0), argv[4]);
    if (argc >= 5 && strcmp(argv[1], "verify") == 0)
        return do_verify(argv[2], (uint32_t)strtoul(argv[3], 0, 0), argv[4]);
    fprintf(stderr, "usage: %s erase <dev> <off> <len> | write <dev> <off> <file> | verify <dev> <off> <file>\n", argv[0]);
    return 2;
}
