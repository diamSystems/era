/*
 * Backstage - Era Language Standard Library
 * Header file for runtime functions
 */

#ifndef BACKSTAGE_H
#define BACKSTAGE_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <time.h>
#include "gc.h"

// String buffer size for inputs and operations
#define BACKSTAGE_BUFFER_SIZE 4096
#define BACKSTAGE_STRING_POOL_SIZE 1024

// String pool for managing dynamic strings
typedef struct {
    char* strings[BACKSTAGE_STRING_POOL_SIZE];
    int count;
} StringPool;

// Global string pool
extern StringPool _era_string_pool;

// String management functions
char* era_string_alloc(const char* str);
char* era_concat(const char* str1, const char* str2);
char* era_string_concat(const char* str1, const char* str2);
char* era_int_to_string(int value);
char* era_double_to_string(double value);
char* era_bool_to_string(bool value);
bool era_string_equals(const char* left, const char* right);
void era_cleanup_strings(void);

// String methods
int era_string_length(const char* str);
char* era_string_substring(const char* str, int start, int end);
char* era_string_toUpper(const char* str);
char* era_string_toLower(const char* str);
char* era_string_split(const char* str, const char* delimiter, int index);
bool era_string_contains(const char* str, const char* substr);
char* era_string_trim(const char* str);
bool era_string_starts_with(const char* str, const char* prefix);
bool era_string_ends_with(const char* str, const char* suffix);
char* era_string_replace(const char* str, const char* old, const char* new_str);

// Dynamic lists: list[int], list[string], etc.
// EraList/EraItem are defined in gc.h (the GC recurses into them).
EraList* era_list_new(void);
int era_list_len(EraList* list);
void era_list_push_int(EraList* list, int value);
void era_list_push_double(EraList* list, double value);
void era_list_push_string(EraList* list, char* value);
void era_list_push_bool(EraList* list, int value);
int era_list_get_int(EraList* list, int index);
double era_list_get_double(EraList* list, int index);
char* era_list_get_string(EraList* list, int index);
int era_list_get_bool(EraList* list, int index);
void era_list_set_int(EraList* list, int index, int value);
void era_list_set_double(EraList* list, int index, double value);
void era_list_set_string(EraList* list, int index, char* value);
void era_list_set_bool(EraList* list, int index, int value);
void era_list_remove_at(EraList* list, int index);
int era_list_remove_int(EraList* list, int index);
double era_list_remove_double(EraList* list, int index);
char* era_list_remove_string(EraList* list, int index);
int era_list_remove_bool(EraList* list, int index);
int era_list_pop_int(EraList* list);
double era_list_pop_double(EraList* list);
char* era_list_pop_string(EraList* list);
int era_list_pop_bool(EraList* list);
EraList* era_list_split(const char* str, const char* delimiter);
void era_list_clear(EraList* list);

// Generic to-string conversion using C11 _Generic
#define era_to_string(x) _Generic((x), \
    int: era_int_to_string, \
    double: era_double_to_string, \
    bool: era_bool_to_string, \
    char*: era_string_alloc, \
    const char*: era_string_alloc, \
    default: era_int_to_string \
)(x)

// I/O functions
void era_sing(const char* format, ...);  // Variadic function like printf
void era_log(const char* format, ...);   // NSLog-style output with timestamp
char* backstage_input(const char* prompt);

// File operations
char* backstage_readFile(const char* path);
void backstage_writeFile(const char* path, const char* content);

// Utility / system functions
char* backstage_now(void);
int backstage_argc_value(void);
char* backstage_argv_get(int index);
int backstage_system(const char* command);

// Environment
char* backstage_env(const char* name);

// Time
void backstage_sleep(int seconds);
void backstage_sleep_ms(int ms);
double backstage_mono(void);

// Filesystem
bool backstage_file_exists(const char* path);
bool backstage_make_dir(const char* path);
bool backstage_remove_file(const char* path);
bool backstage_rename(const char* old_path, const char* new_path);
char* backstage_list_dir(const char* path);

// Processes
int backstage_getpid(void);
int backstage_kill(int pid, int sig);
int backstage_geteuid(void);
char* backstage_exec_capture(const char* command);

// Flat JSON helpers (key lookup in "key":value objects, string escaping)
char* backstage_json_get(const char* json, const char* key);
char* backstage_json_escape(const char* str);

// POSIX extended regex match (REG_NOSUB)
bool backstage_regex_match(const char* text, const char* pattern);

// SIGTERM/SIGINT -> flag polled by daemon main loops
void backstage_install_term_handler(void);
int backstage_term_requested(void);

// Global variables (declared here, defined in backstage.c)
extern int backstage_argc;
extern char** backstage_argv;

// Type conversion helpers
int era_string_to_int(const char* str);
double era_string_to_double(const char* str);
int backstage_parseInt(const char* str);
double backstage_parseDouble(const char* str);
double backstage_file_atime(const char* path);
double backstage_file_mtime(const char* path);
bool backstage_is_link(const char* path);
int backstage_make_symlink(const char* target, const char* path);
double backstage_load_avg(void);
int backstage_file_uid(const char* path);
char* backstage_to_lower(const char* s);
char* backstage_proc_cmdline(int pid);
int backstage_toInt(double x);
double backstage_toDouble(int x);
char* backstage_toString(int x);
char* backstage_toStringD(double x);

// Math library functions
double backstage_sqrt(double x);
double backstage_pow(double base, double exp);
int backstage_abs(int x);
int backstage_random(int min, int max);

// Initialize backstage runtime
void backstage_init(int argc, char* argv[]);
void backstage_cleanup(void);

// GC functions
void backstage_gc_stats(void);
void backstage_gc_collect(void);


double backstage_epoch_now(void);
int backstage_epoch_sec(void);
int backstage_local_hour(void);
long backstage_file_size(const char* path);
bool backstage_is_dir(const char* path);
char* backstage_read_link(const char* path);
char* backstage_environ_get(int pid, const char* name);
long backstage_warm_file(const char* path, long max_bytes);
EraList* backstage_glob(const char* pattern);
EraList* backstage_words(const char* str);
EraList* backstage_json_keys(const char* json, const char* path);

// Process priority (nice value, -20..19)
int backstage_getpriority(int pid);
int backstage_setpriority(int pid, int nice);
#endif // BACKSTAGE_H
