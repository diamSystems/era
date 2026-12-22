/*
 * Backstage - Era Language Standard Library
 * Implementation of runtime functions
 */

#include "backstage.h"
#include <stdarg.h>
#include <ctype.h>
#include <math.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <signal.h>
#include <dirent.h>
#include <regex.h>
#include <errno.h>
#include <glob.h>
#include <time.h>
#include <sys/resource.h>

// Enable GC by default (can be disabled for debugging)
#define USE_GC 1

// Global string pool (legacy, kept for compatibility)
StringPool _era_string_pool = {.count = 0};
int backstage_argc = 0;
char** backstage_argv = NULL;

/*
 * String Management Functions
 */

char* era_string_alloc(const char* str) {
#if USE_GC
    // Use GC for string allocation
    size_t len = strlen(str) + 1;
    char* new_str = (char*)era_gc_alloc(len, ERA_OBJ_STRING);
    if (!new_str) {
        return NULL;
    }
    strcpy(new_str, str);
    return new_str;
#else
    // Legacy string pool
    if (_era_string_pool.count >= BACKSTAGE_STRING_POOL_SIZE) {
        fprintf(stderr, "Error: String pool overflow\n");
        return NULL;
    }
    
    char* new_str = malloc(strlen(str) + 1);
    if (!new_str) {
        fprintf(stderr, "Error: Memory allocation failed\n");
        return NULL;
    }
    
    strcpy(new_str, str);
    _era_string_pool.strings[_era_string_pool.count++] = new_str;
    return new_str;
#endif
}

char* era_concat(const char* str1, const char* str2) {
    // Handle NULL inputs
    if (!str1) str1 = "";
    if (!str2) str2 = "";
    
    const char* s1 = str1;
    const char* s2 = str2;
    
    size_t len = strlen(s1) + strlen(s2) + 1;
    
#if USE_GC
    // Use GC for string allocation
    char* result = (char*)era_gc_alloc(len, ERA_OBJ_STRING);
    if (!result) {
        return NULL;
    }
#else
    // Legacy malloc
    char* result = malloc(len);
    if (!result) {
        fprintf(stderr, "Error: Memory allocation failed\n");
        return NULL;
    }
    
    if (_era_string_pool.count < BACKSTAGE_STRING_POOL_SIZE) {
        _era_string_pool.strings[_era_string_pool.count++] = result;
    }
#endif
    
    strcpy(result, s1);
    strcat(result, s2);
    
    return result;
}

char* era_string_concat(const char* str1, const char* str2) {
    // Same as era_concat - concatenates two strings
    return era_concat(str1, str2);
}

char* era_int_to_string(int value) {
    char buffer[32];
    snprintf(buffer, sizeof(buffer), "%d", value);
    return era_string_alloc(buffer);
}

char* era_double_to_string(double value) {
    char buffer[64];
    snprintf(buffer, sizeof(buffer), "%g", value);
    return era_string_alloc(buffer);
}

char* era_bool_to_string(bool value) {
    return era_string_alloc(value ? "true" : "false");
}

bool era_string_equals(const char* left, const char* right) {
    if (left == right) {
        return true;
    }
    if (!left || !right) {
        return false;
    }
    return strcmp(left, right) == 0;
}

void era_cleanup_strings(void) {
    for (int i = 0; i < _era_string_pool.count; i++) {
        free(_era_string_pool.strings[i]);
    }
    _era_string_pool.count = 0;
}

/*
 * String Methods
 */

int era_string_length(const char* str) {
    if (!str) return 0;
    return strlen(str);
}

char* era_string_substring(const char* str, int start, int end) {
    if (!str) return era_string_alloc("");
    
    int len = strlen(str);
    if (start < 0) start = 0;
    if (end > len) end = len;
    if (start >= end) return era_string_alloc("");
    
    int sub_len = end - start;
    char* result = (char*)era_gc_alloc(sub_len + 1, ERA_OBJ_STRING);
    if (!result) return era_string_alloc("");
    
    strncpy(result, str + start, sub_len);
    result[sub_len] = '\0';
    return result;
}

char* era_string_toUpper(const char* str) {
    if (!str) return era_string_alloc("");
    
    int len = strlen(str);
    char* result = (char*)era_gc_alloc(len + 1, ERA_OBJ_STRING);
    if (!result) return era_string_alloc("");
    
    for (int i = 0; i < len; i++) {
        result[i] = toupper(str[i]);
    }
    result[len] = '\0';
    return result;
}

char* era_string_toLower(const char* str) {
    if (!str) return era_string_alloc("");
    
    int len = strlen(str);
    char* result = (char*)era_gc_alloc(len + 1, ERA_OBJ_STRING);
    if (!result) return era_string_alloc("");
    
    for (int i = 0; i < len; i++) {
        result[i] = tolower(str[i]);
    }
    result[len] = '\0';
    return result;
}

// Split on the FIRST occurrence of the literal delimiter string
// (not a character set like strtok). Returns the index-th field,
// or "" when there are fewer fields.
char* era_string_split(const char* str, const char* delimiter, int index) {
    if (!str || !delimiter || index < 0) return era_string_alloc("");
    size_t dlen = strlen(delimiter);
    if (dlen == 0) return era_string_alloc("");

    const char* field_start = str;
    int current = 0;
    const char* p = str;

    while (current < index) {
        const char* hit = strstr(p, delimiter);
        if (!hit) return era_string_alloc("");
        p = hit + dlen;
        field_start = p;
        current++;
    }

    // Find end of the requested field
    const char* end = strstr(field_start, delimiter);
    size_t flen = end ? (size_t)(end - field_start) : strlen(field_start);

    char* result = (char*)era_gc_alloc(flen + 1, ERA_OBJ_STRING);
    if (!result) return era_string_alloc("");
    memcpy(result, field_start, flen);
    result[flen] = '\0';
    return result;
}

bool era_string_contains(const char* str, const char* substr) {
    if (!str || !substr) return false;
    return strstr(str, substr) != NULL;
}

char* era_string_trim(const char* str) {
    if (!str) return era_string_alloc("");
    while (*str && isspace((unsigned char)*str)) str++;
    size_t len = strlen(str);
    while (len > 0 && isspace((unsigned char)str[len - 1])) len--;
    char* result = (char*)era_gc_alloc(len + 1, ERA_OBJ_STRING);
    if (!result) return era_string_alloc("");
    memcpy(result, str, len);
    result[len] = '\0';
    return result;
}

bool era_string_starts_with(const char* str, const char* prefix) {
    if (!str || !prefix) return false;
    size_t plen = strlen(prefix);
    return strncmp(str, prefix, plen) == 0;
}

bool era_string_ends_with(const char* str, const char* suffix) {
    if (!str || !suffix) return false;
    size_t slen = strlen(str), xlen = strlen(suffix);
    if (xlen > slen) return false;
    return strcmp(str + slen - xlen, suffix) == 0;
}

// Replace every occurrence of `old` with `new_str`. Returns a new string.
char* era_string_replace(const char* str, const char* old, const char* new_str) {
    if (!str || !old || !new_str) return era_string_alloc(str ? str : "");
    size_t olen = strlen(old);
    if (olen == 0) return era_string_alloc(str);

    // Count occurrences to size the result
    size_t count = 0;
    const char* p = str;
    while ((p = strstr(p, old)) != NULL) {
        count++;
        p += olen;
    }
    if (count == 0) return era_string_alloc(str);

    size_t slen = strlen(str), nlen = strlen(new_str);
    size_t out_len = slen + count * (nlen - olen) + 1;
    char* result = (char*)era_gc_alloc(out_len, ERA_OBJ_STRING);
    if (!result) return era_string_alloc(str);

    char* w = result;
    p = str;
    const char* hit;
    while ((hit = strstr(p, old)) != NULL) {
        size_t prefix_len = (size_t)(hit - p);
        memcpy(w, p, prefix_len);
        w += prefix_len;
        memcpy(w, new_str, nlen);
        w += nlen;
        p = hit + olen;
    }
    strcpy(w, p);
    return result;
}

/*
 * Dynamic lists (list[T])
 */

EraList* era_list_new(void) {
    // The list itself is a GC object so rooted EraList* variables keep
    // it (and its string elements, via mark recursion) alive.
    EraList* list = (EraList*)era_gc_alloc(sizeof(EraList), ERA_OBJ_LIST);
    if (!list) return NULL;
    list->count = 0;
    list->capacity = 8;
    list->items = (EraItem*)malloc(sizeof(EraItem) * list->capacity);
    if (!list->items) return NULL;
    return list;
}

int era_list_len(EraList* list) {
    return list ? list->count : 0;
}

static void era_list_reserve(EraList* list) {
    if (list->count < list->capacity) return;
    list->capacity *= 2;
    list->items = (EraItem*)realloc(list->items, sizeof(EraItem) * list->capacity);
}

static void era_list_push_tagged(EraList* list, int tag, EraItem* value) {
    if (!list) return;
    era_list_reserve(list);
    list->items[list->count++] = *value;
    (void)tag;
}

void era_list_push_int(EraList* list, int value) {
    EraItem item; item.tag = 1; item.v.i = value;
    era_list_push_tagged(list, 1, &item);
}

void era_list_push_double(EraList* list, double value) {
    EraItem item; item.tag = 2; item.v.d = value;
    era_list_push_tagged(list, 2, &item);
}

void era_list_push_string(EraList* list, char* value) {
    EraItem item; item.tag = 3; item.v.s = value;
    era_list_push_tagged(list, 3, &item);
}

void era_list_push_bool(EraList* list, int value) {
    EraItem item; item.tag = 4; item.v.b = value ? 1 : 0;
    era_list_push_tagged(list, 4, &item);
}

static int era_list_in_bounds(EraList* list, int index) {
    return list && index >= 0 && index < list->count;
}

int era_list_get_int(EraList* list, int index) {
    if (!era_list_in_bounds(list, index)) return 0;
    EraItem* item = &list->items[index];
    if (item->tag == 1) return (int)item->v.i;
    if (item->tag == 4) return item->v.b;
    if (item->tag == 2) return (int)item->v.d;
    return 0;
}

double era_list_get_double(EraList* list, int index) {
    if (!era_list_in_bounds(list, index)) return 0.0;
    EraItem* item = &list->items[index];
    if (item->tag == 1) return (double)item->v.i;
    if (item->tag == 2) return item->v.d;
    return 0.0;
}

char* era_list_get_string(EraList* list, int index) {
    if (!era_list_in_bounds(list, index)) return era_string_alloc("");
    EraItem* item = &list->items[index];
    if (item->tag == 3) return item->v.s;
    // Non-string element: stringify it so callers always get char*
    if (item->tag == 1) return era_int_to_string((int)item->v.i);
    if (item->tag == 2) return era_double_to_string(item->v.d);
    if (item->tag == 4) return era_bool_to_string(item->v.b);
    return era_string_alloc("");
}

int era_list_get_bool(EraList* list, int index) {
    if (!era_list_in_bounds(list, index)) return 0;
    EraItem* item = &list->items[index];
    if (item->tag == 4) return item->v.b;
    if (item->tag == 1) return item->v.i != 0;
    return 0;
}

void era_list_set_int(EraList* list, int index, int value) {
    if (!era_list_in_bounds(list, index)) return;
    list->items[index].tag = 1;
    list->items[index].v.i = value;
}

void era_list_set_double(EraList* list, int index, double value) {
    if (!era_list_in_bounds(list, index)) return;
    list->items[index].tag = 2;
    list->items[index].v.d = value;
}

void era_list_set_string(EraList* list, int index, char* value) {
    if (!era_list_in_bounds(list, index)) return;
    list->items[index].tag = 3;
    list->items[index].v.s = value;
}

void era_list_set_bool(EraList* list, int index, int value) {
    if (!era_list_in_bounds(list, index)) return;
    list->items[index].tag = 4;
    list->items[index].v.b = value ? 1 : 0;
}

void era_list_remove_at(EraList* list, int index) {
    if (!list || index < 0 || index >= list->count) return;
    for (int i = index; i < list->count - 1; i++) {
        list->items[i] = list->items[i + 1];
    }
    list->count--;
}

// remove(i) returns the removed element (typed per element type)
static EraItem era_list_remove_item(EraList* list, int index) {
    EraItem empty; empty.tag = 0; empty.v.i = 0;
    if (!list || index < 0 || index >= list->count) return empty;
    EraItem out = list->items[index];
    for (int i = index; i < list->count - 1; i++) {
        list->items[i] = list->items[i + 1];
    }
    list->count--;
    return out;
}

int era_list_remove_int(EraList* list, int index) {
    EraItem it = era_list_remove_item(list, index);
    if (it.tag == 1) return (int)it.v.i;
    if (it.tag == 2) return (int)it.v.d;
    if (it.tag == 4) return it.v.b;
    return 0;
}

double era_list_remove_double(EraList* list, int index) {
    EraItem it = era_list_remove_item(list, index);
    if (it.tag == 1) return (double)it.v.i;
    if (it.tag == 2) return it.v.d;
    return 0.0;
}

char* era_list_remove_string(EraList* list, int index) {
    EraItem it = era_list_remove_item(list, index);
    if (it.tag == 3) return it.v.s;
    if (it.tag == 1) return era_int_to_string((int)it.v.i);
    if (it.tag == 2) return era_double_to_string(it.v.d);
    if (it.tag == 4) return era_bool_to_string(it.v.b);
    return era_string_alloc("");
}

int era_list_remove_bool(EraList* list, int index) {
    EraItem it = era_list_remove_item(list, index);
    if (it.tag == 4) return it.v.b;
    if (it.tag == 1) return it.v.i != 0;
    return 0;
}

int era_list_pop_int(EraList* list) {
    if (!list || list->count == 0) return 0;
    int v = era_list_get_int(list, list->count - 1);
    list->count--;
    return v;
}

double era_list_pop_double(EraList* list) {
    if (!list || list->count == 0) return 0.0;
    double v = era_list_get_double(list, list->count - 1);
    list->count--;
    return v;
}

char* era_list_pop_string(EraList* list) {
    if (!list || list->count == 0) return era_string_alloc("");
    char* v = era_list_get_string(list, list->count - 1);
    list->count--;
    return v;
}

int era_list_pop_bool(EraList* list) {
    if (!list || list->count == 0) return 0;
    int v = era_list_get_bool(list, list->count - 1);
    list->count--;
    return v;
}

// Split a string on a literal delimiter into a list[string].
EraList* era_list_split(const char* str, const char* delimiter) {
    EraList* list = era_list_new();
    if (!list || !str) return list;
    size_t dlen = delimiter ? strlen(delimiter) : 0;
    if (dlen == 0) {
        era_list_push_string(list, era_string_alloc(str));
        return list;
    }

    const char* field_start = str;
    const char* p = str;
    const char* hit;
    while ((hit = strstr(p, delimiter)) != NULL) {
        size_t flen = (size_t)(hit - field_start);
        char* field = (char*)era_gc_alloc(flen + 1, ERA_OBJ_STRING);
        if (field) {
            memcpy(field, field_start, flen);
            field[flen] = '\0';
        } else {
            field = era_string_alloc("");
        }
        era_list_push_string(list, field);
        p = hit + dlen;
        field_start = p;
    }
    // Trailing field
    era_list_push_string(list, era_string_alloc(field_start));
    return list;
}

/*
 * I/O Functions
 */

// Shared printf-style engine. Supports standard conversion specs
// (%[flags][width][.precision][length]d/i/u/x/o/f/e/g/a/s/c/%) plus
// Era's %b for booleans. Anything unrecognized prints literally.
static void era_vformat(FILE* out, const char* format, va_list args) {
    const char* p = format;
    while (*p) {
        if (*p != '%' || !*(p + 1)) {
            fputc(*p++, out);
            continue;
        }
        p++;  // consume '%'

        // Copy flags/width/precision/length into a spec buffer verbatim
        char spec[40];
        int si = 0;
        spec[si++] = '%';
        while (*p && strchr("-+ #0", *p) && si < (int)sizeof(spec) - 8) {
            spec[si++] = *p++;
        }
        // '*' width/precision consumes an int argument — inline it
        while (*p && (isdigit((unsigned char)*p) || *p == '*') && si < (int)sizeof(spec) - 12) {
            if (*p == '*') {
                int w = va_arg(args, int);
                // Negative width means left-adjust in printf; the flag
                // slot already passed, so emit the magnitude (right-align).
                si += snprintf(spec + si, sizeof(spec) - si, "%d", w < 0 ? -w : w);
                p++;
            } else {
                spec[si++] = *p++;
            }
        }
        if (*p == '.' && si < (int)sizeof(spec) - 8) {
            spec[si++] = *p++;
            while (*p && (isdigit((unsigned char)*p) || *p == '*') && si < (int)sizeof(spec) - 12) {
                if (*p == '*') {
                    int pr = va_arg(args, int);
                    si += snprintf(spec + si, sizeof(spec) - si, "%d", pr < 0 ? -pr : pr);
                    p++;
                } else {
                    spec[si++] = *p++;
                }
            }
        }
        // Length modifiers (h, hh, l, ll, L, j, z, t)
        if (*p == 'l' || *p == 'h' || *p == 'L' || *p == 'j' || *p == 'z' || *p == 't') {
            if (si < (int)sizeof(spec) - 4) spec[si++] = *p;
            if (*p == 'l' && *(p + 1) == 'l' && si < (int)sizeof(spec) - 4) {
                spec[si++] = *p;
                p++;
            }
            p++;
        }
        char conv = *p;
        if (!conv) { fputs(spec, out); break; }
        p++;

        switch (conv) {
            case 'd': case 'i': {
                // long vs int vs long long
                if (spec[si-1] == 'l') {
                    if (si >= 2 && spec[si-2] == 'l') { spec[si] = 'd'; spec[si+1] = 0; fprintf(out, spec, va_arg(args, long long)); }
                    else { spec[si] = 'd'; spec[si+1] = 0; fprintf(out, spec, va_arg(args, long)); }
                } else {
                    spec[si] = conv; spec[si+1] = 0;
                    fprintf(out, spec, va_arg(args, int));
                }
                break;
            }
            case 'u': case 'x': case 'X': case 'o': {
                spec[si] = conv; spec[si+1] = 0;
                if (spec[si-1] == 'l') {
                    if (si >= 2 && spec[si-2] == 'l') fprintf(out, spec, va_arg(args, unsigned long long));
                    else fprintf(out, spec, va_arg(args, unsigned long));
                } else {
                    fprintf(out, spec, va_arg(args, unsigned int));
                }
                break;
            }
            case 'f': case 'F': case 'e': case 'E': case 'g': case 'G': case 'a': case 'A': {
                spec[si] = conv; spec[si+1] = 0;
                if (spec[si-1] == 'L') fprintf(out, spec, va_arg(args, long double));
                else fprintf(out, spec, va_arg(args, double));
                break;
            }
            case 's': {
                spec[si] = 's'; spec[si+1] = 0;
                fprintf(out, spec, va_arg(args, char*));
                break;
            }
            case 'c': {
                spec[si] = 'c'; spec[si+1] = 0;
                fprintf(out, spec, va_arg(args, int));
                break;
            }
            case 'b': {  // Era boolean
                const char* b = va_arg(args, int) ? "true" : "false";
                // Reuse width/precision by switching conv to 's'
                spec[si] = 's'; spec[si+1] = 0;
                fprintf(out, spec, b);
                break;
            }
            case '%':
                fputc('%', out);
                break;
            default:
                // Unknown specifier: print it literally
                fputc('%', out);
                fputs(spec + 1, out);
                fputc(conv, out);
                break;
        }
    }
}

void era_sing(const char* format, ...) {
    if (!format) return;
    va_list args;
    va_start(args, format);
    era_vformat(stdout, format, args);
    printf("\n");
    va_end(args);
}

void era_log(const char* format, ...) {
    if (!format) return;

    // 1. Get the current time
    time_t now = time(NULL);
    struct tm* t = localtime(&now);
    char time_buf[20];
    // Formats to: 2026-04-18 22:30:15
    strftime(time_buf, sizeof(time_buf), "%Y-%m-%d %H:%M:%S", t);

    // 2. Print the NSLog-style prefix
    printf("[%s] [Backstage] ", time_buf);

    // 3. Format the message with full printf spec support
    va_list args;
    va_start(args, format);
    era_vformat(stdout, format, args);
    printf("\n");
    va_end(args);
}

char* backstage_input(const char* prompt) {
    if (prompt) {
        printf("%s", prompt);
        fflush(stdout);
    }
    
    char* buffer = malloc(BACKSTAGE_BUFFER_SIZE);
    if (!buffer) {
        fprintf(stderr, "Error: Memory allocation failed\n");
        return NULL;
    }
    
    if (fgets(buffer, BACKSTAGE_BUFFER_SIZE, stdin) == NULL) {
        free(buffer);
        return era_string_alloc("");
    }
    
    // Remove trailing newline
    size_t len = strlen(buffer);
    if (len > 0 && buffer[len - 1] == '\n') {
        buffer[len - 1] = '\0';
    }
    
    char* result = era_string_alloc(buffer);
    free(buffer);
    return result;
}

/*
 * File Operations
 */

char* backstage_readFile(const char* path) {
    FILE* file = fopen(path, "r");
    if (!file) {
        fprintf(stderr, "Error: Cannot open file '%s'\n", path);
        return era_string_alloc("");
    }
    
    // Get file size
    fseek(file, 0, SEEK_END);
    long size = ftell(file);
    fseek(file, 0, SEEK_SET);
    
    // Read file
    char* buffer = malloc(size + 1);
    if (!buffer) {
        fprintf(stderr, "Error: Memory allocation failed\n");
        fclose(file);
        return era_string_alloc("");
    }
    
    size_t read_size = fread(buffer, 1, size, file);
    buffer[read_size] = '\0';
    fclose(file);
    
    char* result = era_string_alloc(buffer);
    free(buffer);
    return result;
}

void backstage_writeFile(const char* path, const char* content) {
    FILE* file = fopen(path, "w");
    if (!file) {
        fprintf(stderr, "Error: Cannot open file '%s' for writing\n", path);
        return;
    }
    
    fprintf(file, "%s", content);
    fclose(file);
}

/*
 * Utility Functions
 */

char* backstage_now(void) {
    time_t now = time(NULL);
    struct tm* t = localtime(&now);
    
    char buffer[64];
    strftime(buffer, sizeof(buffer), "%Y-%m-%d %H:%M:%S", t);
    
    return era_string_alloc(buffer);
}

int backstage_argc_value(void) {
    return backstage_argc;
}

char* backstage_argv_get(int index) {
    if (!backstage_argv || index < 0 || index >= backstage_argc) {
        return era_string_alloc("");
    }
    return era_string_alloc(backstage_argv[index]);
}

int backstage_system(const char* command) {
    if (!command) {
        return -1;
    }
    return system(command);
}

/*
 * Type Conversion Helpers
 */

int era_string_to_int(const char* str) {
    return atoi(str);
}

double era_string_to_double(const char* str) {
    return atof(str);
}

int backstage_toInt(double x) {
    return (int)x;
}

double backstage_toDouble(int x) {
    return (double)x;
}

char* backstage_toString(int x) {
    return era_int_to_string(x);
}

char* backstage_toStringD(double x) {
    return era_double_to_string(x);
}

int backstage_parseInt(const char* str) {
    if (!str) return 0;
    return atoi(str);
}

double backstage_parseDouble(const char* str) {
    if (!str) return 0.0;
    return atof(str);
}

/*
 * Math Library Functions
 */

double backstage_sqrt(double x) {
    if (x < 0) return 0.0;
    return sqrt(x);
}

double backstage_pow(double base, double exp) {
    return pow(base, exp);
}

int backstage_abs(int x) {
    return abs(x);
}

int backstage_random(int min, int max) {
    if (min > max) {
        int temp = min;
        min = max;
        max = temp;
    }
    return min + (rand() % (max - min + 1));
}

/*
 * Daemon-support helpers (env, time, fs, processes, JSON, regex, signals)
 */

char* backstage_env(const char* name) {
    if (!name) return era_string_alloc("");
    char* v = getenv(name);
    return era_string_alloc(v ? v : "");
}

void backstage_sleep(int seconds) {
    if (seconds > 0) sleep((unsigned int)seconds);
}

void backstage_sleep_ms(int ms) {
    if (ms > 0) usleep((useconds_t)ms * 1000);
}

double backstage_mono(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

bool backstage_file_exists(const char* path) {
    if (!path) return false;
    return access(path, F_OK) == 0;
}

// mkdir -p: create path and any missing parents
static int backstage_mkdir_p(const char* path) {
    char tmp[4096];
    size_t len = strlen(path);
    if (len == 0 || len >= sizeof(tmp)) return -1;
    strcpy(tmp, path);
    // Strip trailing slashes (but keep "/")
    while (len > 1 && tmp[len - 1] == '/') tmp[--len] = 0;
    for (char* p = tmp + 1; *p; p++) {
        if (*p == '/') {
            *p = 0;
            if (mkdir(tmp, 0755) != 0 && errno != EEXIST) return -1;
            *p = '/';
        }
    }
    if (mkdir(tmp, 0755) != 0 && errno != EEXIST) return -1;
    return 0;
}

bool backstage_make_dir(const char* path) {
    return path && backstage_mkdir_p(path) == 0;
}

bool backstage_remove_file(const char* path) {
    return path && unlink(path) == 0;
}

bool backstage_rename(const char* old_path, const char* new_path) {
    return old_path && new_path && rename(old_path, new_path) == 0;
}

// List directory entries (names only, one per line, sorted not guaranteed)
char* backstage_list_dir(const char* path) {
    size_t cap = 4096, len = 0;
    char* buf = (char*)malloc(cap);
    if (!buf) return era_string_alloc("");
    buf[0] = 0;
    DIR* d = opendir(path);
    if (!d) { free(buf); return era_string_alloc(""); }
    struct dirent* e;
    while ((e = readdir(d)) != NULL) {
        if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, "..")) continue;
        size_t need = len + strlen(e->d_name) + 2;
        if (need > cap) {
            cap *= 2;
            buf = (char*)realloc(buf, cap);
            if (!buf) { closedir(d); return era_string_alloc(""); }
        }
        len += sprintf(buf + len, "%s\n", e->d_name);
    }
    closedir(d);
    char* out = era_string_alloc(buf);
    free(buf);
    return out;
}

int backstage_getpid(void) {
    return (int)getpid();
}

int backstage_kill(int pid, int sig) {
    return kill((pid_t)pid, sig);
}

int backstage_geteuid(void) {
    return (int)geteuid();
}

// Run command via popen, capture combined stdout, return as string.
char* backstage_exec_capture(const char* command) {
    if (!command) return era_string_alloc("");
    FILE* fp = popen(command, "r");
    if (!fp) return era_string_alloc("");
    size_t cap = 8192, len = 0;
    char* buf = (char*)malloc(cap);
    if (!buf) { pclose(fp); return era_string_alloc(""); }
    size_t n;
    while ((n = fread(buf + len, 1, cap - len - 1, fp)) > 0) {
        len += n;
        if (len + 2048 > cap) {
            cap *= 2;
            buf = (char*)realloc(buf, cap);
            if (!buf) { pclose(fp); return era_string_alloc(""); }
        }
    }
    buf[len] = 0;
    pclose(fp);
    // Trim trailing newline for convenience
    while (len > 0 && (buf[len-1] == '\n' || buf[len-1] == '\r')) buf[--len] = 0;
    char* out = era_string_alloc(buf);
    free(buf);
    return out;
}

// Find the extent of a JSON string starting at p (which points at the
// opening quote); returns pointer just past the closing quote.
static const char* json_string_end(const char* p) {
    p++;  // skip opening quote
    while (*p) {
        if (*p == '\\' && *(p + 1)) { p += 2; continue; }
        if (*p == '"') return p + 1;
        p++;
    }
    return p;
}

// Find the matching close brace for the '{' at p, respecting strings.
static const char* json_object_end(const char* p) {
    int depth = 0;
    while (*p) {
        if (*p == '"') { p = json_string_end(p); continue; }
        if (*p == '{') depth++;
        else if (*p == '}' && --depth == 0) return p + 1;
        p++;
    }
    return p;
}

// Find the matching close bracket for the '[' at p, respecting strings.
static const char* json_array_end(const char* p) {
    int depth = 0;
    while (*p) {
        if (*p == '"') { p = json_string_end(p); continue; }
        if (*p == '[') depth++;
        else if (*p == ']' && --depth == 0) return p + 1;
        p++;
    }
    return p;
}

// Locate `"key"` inside a JSON object body [start,end). Returns pointer to
// the ':' or NULL.
static const char* json_find_key(const char* start, const char* end, const char* key) {
    size_t klen = strlen(key);
    const char* p = start;
    while (p < end) {
        if (*p == '"') {
            const char* sEnd = json_string_end(p);
            // Compare key content (unescaped comparison: keys are simple)
            if ((size_t)(sEnd - p - 2) == klen && strncmp(p + 1, key, klen) == 0) {
                const char* q = sEnd;
                while (q < end && (*q == ' ' || *q == '\t' || *q == '\n' || *q == '\r')) q++;
                if (q < end && *q == ':') return q;
            }
            p = sEnd;
        } else {
            p++;
        }
    }
    return NULL;
}

// Read a JSON value starting at p (after colon+ws). Dispatches to the
// appropriate extractor; returns GC-allocated string or "".
static char* json_read_value(const char* p, const char* end);

static char* json_read_string_val(const char* p, const char* end) {
    // p points at opening quote
    p++;
    size_t cap = 256, len = 0;
    char* buf = (char*)malloc(cap);
    if (!buf) return era_string_alloc("");
    while (p < end && *p != '"') {
        char c = *p;
        if (c == '\\' && p + 1 < end) {
            p++;
            switch (*p) {
                case 'n': c = '\n'; break;
                case 't': c = '\t'; break;
                case 'r': c = '\r'; break;
                case 'b': c = '\b'; break;
                case 'f': c = '\f'; break;
                default:  c = *p; break;
            }
        }
        if (len + 2 > cap) { cap *= 2; buf = (char*)realloc(buf, cap); }
        buf[len++] = c;
        p++;
    }
    buf[len] = 0;
    char* out = era_string_alloc(buf);
    free(buf);
    return out;
}

// A JSON container span: [inner_start, inner_end) plus kind.
typedef struct {
    const char* start;   // first byte inside the container
    const char* end;     // one past the matching close brace/bracket
    int is_array;
} JsonSpan;

// Parse a container starting at *p ('{' or '['). Returns 1 on success.
static int json_span_at(const char* p, const char* limit, JsonSpan* out) {
    while (p < limit && (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r')) p++;
    if (p >= limit || (*p != '{' && *p != '[')) return 0;
    const char* e = (*p == '{') ? json_object_end(p) : json_array_end(p);
    if (e <= p) return 0;
    out->start = p + 1;
    out->end = e - 1;    // exclude the closing brace/bracket
    out->is_array = (*p == '[');
    return 1;
}

// End (one past) of the JSON value starting at p.
static const char* json_value_end(const char* p, const char* limit) {
    while (p < limit && (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r')) p++;
    if (p >= limit) return limit;
    if (*p == '"') return json_string_end(p);
    if (*p == '{') return json_object_end(p);
    if (*p == '[') return json_array_end(p);
    while (p < limit && *p != ',' && *p != '}' && *p != ']' &&
           *p != ' ' && *p != '\t' && *p != '\n' && *p != '\r') p++;
    return p;
}

// Pointer to the n-th (0-based) element inside an array body, or NULL.
static const char* json_element_at(const char* body, const char* bodyEnd, long n) {
    const char* p = body;
    long idx = 0;
    while (p < bodyEnd) {
        while (p < bodyEnd && (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r' || *p == ',')) p++;
        if (p >= bodyEnd) return NULL;
        if (idx == n) return p;
        p = json_value_end(p, bodyEnd);
        idx++;
    }
    return NULL;
}

// Number of elements in an array body.
static long json_element_count(const char* body, const char* bodyEnd) {
    long n = 0;
    const char* p = body;
    while (p < bodyEnd) {
        while (p < bodyEnd && (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r' || *p == ',')) p++;
        if (p >= bodyEnd) break;
        p = json_value_end(p, bodyEnd);
        n++;
    }
    return n;
}

// Extract one dotted-path segment.
static void json_next_seg(const char** pp, char* seg, size_t segsz) {
    const char* p = *pp;
    size_t sl = 0;
    while (*p && *p != '.' && sl < segsz - 1) seg[sl++] = *p++;
    seg[sl] = 0;
    if (*p == '.') p++;
    *pp = p;
}

static int json_seg_is_index(const char* seg) {
    if (!*seg) return 0;
    for (const char* q = seg; *q; q++) if (*q < '0' || *q > '9') return 0;
    return 1;
}

// Navigate to the value addressed by a dotted path. On success fills
// val (pointer to value start) and returns 1.
static int json_navigate(JsonSpan* root, const char* limit, const char* path,
                         const char** val, const char** valEnd) {
    JsonSpan cur = *root;
    const char* p = path;
    char seg[128];

    for (;;) {
        json_next_seg(&p, seg, sizeof(seg));
        const char* v = NULL;

        if (!cur.is_array) {
            const char* colon = json_find_key(cur.start, cur.end, seg);
            if (!colon) return 0;
            v = colon + 1;
            while (v < cur.end && (*v == ' ' || *v == '\t' || *v == '\n' || *v == '\r')) v++;
        } else {
            if (!json_seg_is_index(seg)) return 0;
            v = json_element_at(cur.start, cur.end, atol(seg));
            if (!v) return 0;
        }
        if (!v || v >= cur.end) return 0;

        if (!*p) {
            *val = v;
            *valEnd = json_value_end(v, cur.end);
            return 1;
        }
        // Descend into container value
        JsonSpan next;
        if (!json_span_at(v, cur.end, &next)) return 0;
        cur = next;
    }
}

// Walk dotted path; objects via keys, arrays via numeric segments.
static char* json_walk(JsonSpan* root, const char* limit, const char* path) {
    const char* v, *vend;
    if (!json_navigate(root, limit, path, &v, &vend)) return era_string_alloc("");
    return json_read_value(v, vend);
}

static char* json_read_value(const char* p, const char* end) {
    if (p >= end) return era_string_alloc("");
    if (*p == '"') return json_read_string_val(p, end);
    if (*p == '{' || *p == '[') {
        // Serialize the raw composite value
        const char* e;
        if (*p == '{') e = json_object_end(p); else {
            int depth = 0; e = p;
            while (e < end) {
                if (*e == '"') { e = json_string_end(e); continue; }
                if (*e == '[') depth++;
                else if (*e == ']' && --depth == 0) { e++; break; }
                e++;
            }
        }
        size_t n = (size_t)(e - p);
        char* out = (char*)era_gc_alloc(n + 1, ERA_OBJ_STRING);
        if (!out) return era_string_alloc("");
        memcpy(out, p, n); out[n] = 0;
        return out;
    }
    // number / true / false / null — read until delimiter
    const char* start = p;
    while (p < end && *p != ',' && *p != '}' && *p != ']' &&
           *p != ' ' && *p != '\t' && *p != '\n' && *p != '\r') p++;
    size_t len = (size_t)(p - start);
    char* out = (char*)era_gc_alloc(len + 1, ERA_OBJ_STRING);
    if (!out) return era_string_alloc("");
    memcpy(out, start, len);
    out[len] = 0;
    return out;
}

// JSON lookup with dotted-path support: "a.b.c" walks nested objects.
// Leaf values: strings are unescaped, numbers/bools/null verbatim,
// objects/arrays returned as raw JSON text. Missing → "".
char* backstage_json_get(const char* json, const char* key) {
    if (!json || !key) return era_string_alloc("");
    const char* jend = json + strlen(json);
    JsonSpan root;
    if (json_span_at(json, jend, &root)) {
        return json_walk(&root, jend, key);
    }
    // Not a container: try flat key search as a fallback
    char pat[512];
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    const char* p = strstr(json, pat);
    if (!p) return era_string_alloc("");
    p += strlen(pat);
    while (p < jend && (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r')) p++;
    if (p >= jend || *p != ':') return era_string_alloc("");
    p++;
    while (p < jend && (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r')) p++;
    return json_read_value(p, jend);
}

// List the keys (or array indices as "0".."n-1") of the JSON container at
// a dotted path. Empty path "" lists the root. Returns list[string].
EraList* backstage_json_keys(const char* json, const char* path) {
    EraList* out = era_list_new();
    if (!json) return out;
    const char* jend = json + strlen(json);
    JsonSpan root;
    if (!json_span_at(json, jend, &root)) return out;

    JsonSpan cur = root;
    const char* p = path ? path : "";

    // Navigate to the value at `path`; it must itself be a container.
    if (*p) {
        const char* v, *vend;
        if (!json_navigate(&cur, jend, p, &v, &vend)) return out;
        JsonSpan next;
        if (!json_span_at(v, vend, &next)) return out;
        cur = next;
    }

    if (!cur.is_array) {
        // Collect object keys
        const char* k = cur.start;
        while (k < cur.end) {
            while (k < cur.end && (*k == ' ' || *k == '\t' || *k == '\n' || *k == '\r' || *k == ',')) k++;
            if (k >= cur.end || *k != '"') break;
            const char* sEnd = json_string_end(k);
            // key content between quotes (assume no escapes in keys)
            size_t klen = (size_t)(sEnd - k - 2);
            char* key = (char*)era_gc_alloc(klen + 1, ERA_OBJ_STRING);
            if (key) {
                memcpy(key, k + 1, klen);
                key[klen] = 0;
                era_list_push_string(out, key);
            }
            k = sEnd;
            // skip to ':'
            while (k < cur.end && *k != ':') k++;
            if (k < cur.end) k++;
            // skip the value
            k = json_value_end(k, cur.end);
        }
    } else {
        long n = json_element_count(cur.start, cur.end);
        for (long i = 0; i < n; i++) {
            char num[24];
            snprintf(num, sizeof(num), "%ld", i);
            era_list_push_string(out, era_string_alloc(num));
        }
    }
    return out;
}

// Escape a string for embedding inside a JSON string literal.
char* backstage_json_escape(const char* str) {
    if (!str) return era_string_alloc("");
    size_t cap = strlen(str) * 2 + 1, len = 0;
    char* buf = (char*)malloc(cap);
    if (!buf) return era_string_alloc("");
    for (const char* p = str; *p; p++) {
        const char* rep = NULL;
        char tmp[8];
        switch (*p) {
            case '"':  rep = "\\\""; break;
            case '\\': rep = "\\\\"; break;
            case '\n': rep = "\\n"; break;
            case '\r': rep = "\\r"; break;
            case '\t': rep = "\\t"; break;
            default:
                if ((unsigned char)*p < 0x20) {
                    snprintf(tmp, sizeof(tmp), "\\u%04x", (unsigned char)*p);
                    rep = tmp;
                }
        }
        const char* s = rep ? rep : (char[]){*p, 0};
        size_t rl = strlen(s);
        if (len + rl + 1 > cap) { cap *= 2; buf = (char*)realloc(buf, cap); }
        memcpy(buf + len, s, rl);
        len += rl;
    }
    buf[len] = 0;
    char* out = era_string_alloc(buf);
    free(buf);
    return out;
}

bool backstage_regex_match(const char* text, const char* pattern) {
    if (!text || !pattern) return false;
    regex_t re;
    if (regcomp(&re, pattern, REG_EXTENDED | REG_NOSUB) != 0) return false;
    bool m = regexec(&re, text, 0, NULL, 0) == 0;
    regfree(&re);
    return m;
}

// Wall-clock epoch seconds (double, like time.time()).
double backstage_epoch_now(void) {
    return (double)time(NULL);
}

// Wall-clock epoch seconds as int (for timestamps/histograms).
int backstage_epoch_sec(void) {
    return (int)time(NULL);
}

// Local hour of day 0-23.
int backstage_local_hour(void) {
    time_t now = time(NULL);
    struct tm* t = localtime(&now);
    return t ? t->tm_hour : 0;
}

// File size in bytes, or -1 on error.
long backstage_file_size(const char* path) {
    struct stat st;
    if (!path || stat(path, &st) != 0) return -1;
    return (long)st.st_size;
}

// True if path is a directory.
bool backstage_is_dir(const char* path) {
    struct stat st;
    if (!path || stat(path, &st) != 0) return false;
    return S_ISDIR(st.st_mode);
}

// readlink() — returns link target or "".
char* backstage_read_link(const char* path) {
    if (!path) return era_string_alloc("");
    char buf[4096];
    ssize_t n = readlink(path, buf, sizeof(buf) - 1);
    if (n < 0) return era_string_alloc("");
    buf[n] = 0;
    return era_string_alloc(buf);
}

// lstat-based atime/mtime as epoch seconds (double), -1 on error.
// lstat so symlinks report their own times, not the target's.
double backstage_file_atime(const char* path) {
    struct stat st;
    if (!path || lstat(path, &st) != 0) return -1.0;
    return (double)st.st_atime;
}

double backstage_file_mtime(const char* path) {
    struct stat st;
    if (!path || lstat(path, &st) != 0) return -1.0;
    return (double)st.st_mtime;
}

// True if path is a symbolic link.
bool backstage_is_link(const char* path) {
    struct stat st;
    if (!path || lstat(path, &st) != 0) return false;
    return S_ISLNK(st.st_mode);
}

// Create a symlink at `path` pointing to `target`. 1 on success.
int backstage_make_symlink(const char* target, const char* path) {
    if (!target || !path) return 0;
    if (symlink(target, path) != 0) return 0;
    return 1;
}

// Owner uid of a file (stat), -1 on error.
int backstage_file_uid(const char* path) {
    struct stat st;
    if (!path || stat(path, &st) != 0) return -1;
    return (int)st.st_uid;
}

// Lowercase copy of a string (GC-allocated).
char* backstage_to_lower(const char* s) {
    if (!s) return era_string_alloc("");
    size_t n = strlen(s);
    char* out = (char*)malloc(n + 1);
    if (!out) return era_string_alloc("");
    for (size_t i = 0; i < n; i++) out[i] = (char)tolower((unsigned char)s[i]);
    out[n] = 0;
    char* r = era_string_alloc(out);
    free(out);
    return r;
}

// /proc/<pid>/cmdline with NUL separators replaced by spaces.
char* backstage_proc_cmdline(int pid) {
    char path[64];
    snprintf(path, sizeof(path), "/proc/%d/cmdline", pid);
    FILE* f = fopen(path, "rb");
    if (!f) return era_string_alloc("");
    size_t cap = 8192, n = 0;
    char* buf = (char*)malloc(cap);
    if (!buf) { fclose(f); return era_string_alloc(""); }
    size_t r;
    while ((r = fread(buf + n, 1, cap - n - 1, f)) > 0) {
        n += r;
        if (n + 1 >= cap) {
            cap *= 2;
            buf = (char*)realloc(buf, cap);
            if (!buf) { fclose(f); return era_string_alloc(""); }
        }
    }
    fclose(f);
    for (size_t i = 0; i < n; i++) if (buf[i] == '\0') buf[i] = ' ';
    buf[n] = 0;
    char* out = era_string_alloc(buf);
    free(buf);
    return out;
}

// 1-minute load average (getloadavg), -1 when unavailable.
double backstage_load_avg(void) {
    double la[3];
    if (getloadavg(la, 3) != 3) return -1.0;
    return la[0];
}

// Read one variable from /proc/<pid>/environ (NUL-separated entries).
// Returns "" if the process is gone or the var is unset.
char* backstage_environ_get(int pid, const char* name) {
    if (!name) return era_string_alloc("");
    char path[64];
    snprintf(path, sizeof(path), "/proc/%d/environ", pid);
    FILE* f = fopen(path, "rb");
    if (!f) return era_string_alloc("");
    size_t nlen = strlen(name);
    char* buf = (char*)malloc(65536);
    if (!buf) { fclose(f); return era_string_alloc(""); }
    size_t n = fread(buf, 1, 65535, f);
    fclose(f);
    buf[n] = 0;
    char* out = era_string_alloc("");
    size_t pos = 0;
    while (pos < n) {
        char* eq = memchr(buf + pos, '=', n - pos);
        if (!eq) break;
        size_t klen = (size_t)(eq - (buf + pos));
        if (klen == nlen && strncmp(buf + pos, name, nlen) == 0) {
            char* val = eq + 1;
            size_t vlen = 0;
            while (pos + klen + 1 + vlen < n && buf[pos + klen + 1 + vlen] != 0) vlen++;
            // The empty-string alloc above is unrooted garbage; the GC
            // collects it. Never free() a GC payload directly — it is not
            // a malloc chunk start and corrupts the heap.
            char* r = (char*)era_gc_alloc(vlen + 1, ERA_OBJ_STRING);
            if (r) { memcpy(r, val, vlen); r[vlen] = 0; out = r; }
            break;
        }
        // advance past this NUL-terminated entry
        char* nul = memchr(eq, 0, n - (size_t)(eq - buf));
        if (!nul) break;
        pos = (size_t)(nul - buf) + 1;
    }
    free(buf);
    return out;
}

// Warm a file into the page cache: read it in chunks, discard contents.
// Returns bytes read, or -1 on error. Stops at max_bytes if > 0.
long backstage_warm_file(const char* path, long max_bytes) {
    if (!path) return -1;
    FILE* f = fopen(path, "rb");
    if (!f) return -1;
    char buf[65536];
    long total = 0;
    size_t n;
    while ((n = fread(buf, 1, sizeof(buf), f)) > 0) {
        total += (long)n;
        if (max_bytes > 0 && total >= max_bytes) break;
    }
    fclose(f);
    return total;
}

// Split a string on whitespace runs -> list[string] (like Python str.split()).
EraList* backstage_words(const char* str) {
    EraList* out = era_list_new();
    if (!str) return out;
    const char* p = str;
    while (*p) {
        while (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r' || *p == '\f' || *p == '\v') p++;
        if (!*p) break;
        const char* start = p;
        while (*p && !(*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r' || *p == '\f' || *p == '\v')) p++;
        size_t len = (size_t)(p - start);
        char* w = (char*)era_gc_alloc(len + 1, ERA_OBJ_STRING);
        if (w) { memcpy(w, start, len); w[len] = 0; era_list_push_string(out, w); }
    }
    return out;
}

// glob(3) wrapper: expand a pattern into list[string] of matches.
EraList* backstage_glob(const char* pattern) {
    EraList* out = era_list_new();
    if (!pattern) return out;
    glob_t g;
    if (glob(pattern, 0, NULL, &g) != 0) return out;
    for (size_t i = 0; i < g.gl_pathc; i++) {
        era_list_push_string(out, era_string_alloc(g.gl_pathv[i]));
    }
    globfree(&g);
    return out;
}

// ── Signal handling ─────────────────────────────────────

static volatile sig_atomic_t era_term_flag = 0;

static void era_term_handler(int sig) {
    (void)sig;
    era_term_flag = 1;
}

void backstage_install_term_handler(void) {
    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = era_term_handler;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGTERM, &sa, NULL);
    sigaction(SIGINT, &sa, NULL);
}

int backstage_term_requested(void) {
    return (int)era_term_flag;
}

/*
 * Runtime Initialization
 */

void backstage_init(int argc, char* argv[]) {
    backstage_argc = argc;
    backstage_argv = argv;
    
#if USE_GC
    // Initialize garbage collector
    era_gc_init();
#endif
}

void backstage_cleanup(void) {
#if USE_GC
    // Shutdown GC and free all objects
    era_gc_shutdown();
#else
    // Legacy string pool cleanup
    era_cleanup_strings();
#endif
}

/*
 * GC Utility Functions
 */

void backstage_gc_stats(void) {
#if USE_GC
    era_gc_print_stats();
#else
    printf("GC is not enabled (compiled with legacy string pool)\n");
#endif
}

void backstage_gc_collect(void) {
#if USE_GC
    era_gc_force_collect();
#else
    printf("GC is not enabled\n");
#endif
}

// Empty a list in place. Elements are GC objects — dropping the
// references is enough; the collector reclaims them.
void era_list_clear(EraList* list) {
    if (!list) return;
    list->count = 0;
}

// Nice value of a process (-20..19). Returns -1000 on error
// (getpriority legitimately returns -1, so errno is the only
// reliable failure signal).
int backstage_getpriority(int pid) {
    errno = 0;
    int nice = getpriority(PRIO_PROCESS, pid);
    if (errno != 0) return -1000;
    return nice;
}

// Set nice value; 0 on success, -1 on failure.
int backstage_setpriority(int pid, int nice) {
    return setpriority(PRIO_PROCESS, pid, nice);
}
