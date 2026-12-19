/*
 * Era Language Garbage Collector
 * Simple mark-and-sweep GC for automatic memory management
 */

#ifndef ERA_GC_H
#define ERA_GC_H

#include <stddef.h>
#include <stdbool.h>

// GC Configuration
#define ERA_GC_INITIAL_THRESHOLD 1024 * 100  // 100KB initial threshold
#define ERA_GC_HEAP_GROW_FACTOR 2            // Double heap on each GC

// Object types that can be garbage collected
typedef enum {
    ERA_OBJ_STRING,
    ERA_OBJ_ARRAY,
    ERA_OBJ_LIST,
    ERA_OBJ_STRUCT
} EraObjectType;

// GC Object header (prepended to all heap allocations)
typedef struct EraObject {
    EraObjectType type;
    bool marked;              // For mark-and-sweep
    bool tenure;              // Survives one GC cycle after allocation
    size_t size;              // Size in bytes
    struct EraObject* next;   // Linked list of all objects
} EraObject;

// Dynamic list storage (list[T] in Era). Defined here so the GC
// can recurse into list contents during marking.
typedef struct {
    int tag;  // 1=int, 2=double, 3=string, 4=bool
    union {
        long i;
        double d;
        char* s;
        int b;
    } v;
} EraItem;

typedef struct EraList {
    int count;
    int capacity;
    EraItem* items;
} EraList;

// GC Statistics
typedef struct {
    size_t objects_allocated;
    size_t bytes_allocated;
    size_t collections_performed;
    size_t objects_freed;
    size_t bytes_freed;
} EraGCStats;

// GC State
typedef struct {
    EraObject* first_object;   // Head of object linked list
    size_t bytes_allocated;    // Current heap size
    size_t next_gc;            // Trigger GC at this threshold
    EraGCStats stats;          // Statistics
    bool enabled;              // Can disable for debugging
} EraGC;

// Global GC instance
extern EraGC era_gc;

// GC Functions
void era_gc_init(void);
void era_gc_shutdown(void);
void* era_gc_alloc(size_t size, EraObjectType type);
void era_gc_collect(void);
void era_gc_mark_object(void* ptr);
void era_gc_print_stats(void);

// Mark roots (variables that are currently in use)
// These need to be called by the transpiler
void era_gc_add_root(void** root);
void era_gc_remove_root(void** root);

// Utility functions
void era_gc_set_enabled(bool enabled);
void era_gc_force_collect(void);

// Convenience wrappers
#define ERA_GC_ALLOC(type) era_gc_alloc(sizeof(type), ERA_OBJ_STRING)
#define ERA_GC_ALLOC_ARRAY(type, count) era_gc_alloc(sizeof(type) * (count), ERA_OBJ_ARRAY)

#endif // ERA_GC_H
