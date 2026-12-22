/*
 * Era Language Garbage Collector
 * Simple mark-and-sweep garbage collector for automatic memory management
 */

#include "gc.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Global GC instance
EraGC era_gc = {
    .first_object = NULL,
    .bytes_allocated = 0,
    .next_gc = ERA_GC_INITIAL_THRESHOLD,
    .stats = {0},
    .enabled = true
};

// Root stack for tracking local variables
#define MAX_ROOTS 1024
static void** gc_roots[MAX_ROOTS];
static int gc_root_count = 0;

/*
 * Initialize the garbage collector
 */
void era_gc_init(void) {
    era_gc.first_object = NULL;
    era_gc.bytes_allocated = 0;
    era_gc.next_gc = ERA_GC_INITIAL_THRESHOLD;
    era_gc.enabled = true;
    memset(&era_gc.stats, 0, sizeof(EraGCStats));
    gc_root_count = 0;
}

/*
 * Shutdown GC and free all objects
 */
void era_gc_shutdown(void) {
    if (!era_gc.enabled) return;
    
    EraObject* obj = era_gc.first_object;
    while (obj) {
        EraObject* next = obj->next;
        if (obj->type == ERA_OBJ_LIST) {
            EraList* list = (EraList*)((char*)obj + sizeof(EraObject));
            if (list) free(list->items);
        }
        free(obj);
        obj = next;
    }
    
    era_gc.first_object = NULL;
    era_gc.bytes_allocated = 0;
}

/*
 * Get object header from user pointer
 */
static inline EraObject* get_object_header(void* ptr) {
    if (!ptr) return NULL;
    return (EraObject*)((char*)ptr - sizeof(EraObject));
}

/*
 * Get user pointer from object header
 */
static inline void* get_user_pointer(EraObject* obj) {
    if (!obj) return NULL;
    return (void*)((char*)obj + sizeof(EraObject));
}

/*
 * Mark phase: Mark all reachable objects
 */
static void mark_roots(void) {
    // Mark all objects referenced by roots (local variables, globals)
    for (int i = 0; i < gc_root_count; i++) {
        if (gc_roots[i] && *gc_roots[i]) {
            void* ptr = *gc_roots[i];
            era_gc_mark_object(ptr);
        }
    }
}

/*
 * Mark an object as reachable
 */
void era_gc_mark_object(void* ptr) {
    if (!ptr) return;
    
    EraObject* obj = get_object_header(ptr);
    
    // Already marked - avoid infinite recursion
    if (obj->marked) return;
    
    obj->marked = true;
    
    // Recurse into container contents
    if (obj->type == ERA_OBJ_LIST) {
        EraList* list = (EraList*)get_user_pointer(obj);
        if (list && list->items) {
            for (int i = 0; i < list->count; i++) {
                if (list->items[i].tag == 3 && list->items[i].v.s) {
                    era_gc_mark_object(list->items[i].v.s);
                }
            }
        }
    }
    // TODO: ERA_OBJ_STRUCT field marking when structs hold GC strings
}

/*
 * Sweep phase: Free unmarked objects
 */
static void sweep(void) {
    EraObject** obj_ptr = &era_gc.first_object;
    
    while (*obj_ptr) {
        EraObject* obj = *obj_ptr;
        
        // New objects (tenure == false) get one grace cycle: they may be
        // unrooted temporaries still being evaluated in an expression.
        if (!obj->marked && obj->tenure) {
            // Object is garbage - remove from list and free
            *obj_ptr = obj->next;
            
            // EraList payloads own a malloc'd items array the header
            // free() does not cover.
            if (obj->type == ERA_OBJ_LIST) {
                EraList* list = (EraList*)get_user_pointer(obj);
                if (list) free(list->items);
            }
            
            era_gc.stats.objects_freed++;
            era_gc.stats.bytes_freed += obj->size + sizeof(EraObject);
            era_gc.bytes_allocated -= (obj->size + sizeof(EraObject));
            
            free(obj);
        } else {
            // Object is still alive (or too new to judge) - unmark and
            // grant tenure so it becomes collectable next cycle.
            obj->marked = false;
            obj->tenure = true;
            obj_ptr = &obj->next;
        }
    }
}

/*
 * Run garbage collection
 */
void era_gc_collect(void) {
    if (!era_gc.enabled) return;
    
    size_t bytes_before = era_gc.bytes_allocated;
    
    // Mark phase
    mark_roots();
    
    // Sweep phase
    sweep();
    
    // Grow heap threshold
    era_gc.next_gc = era_gc.bytes_allocated * ERA_GC_HEAP_GROW_FACTOR;
    if (era_gc.next_gc < ERA_GC_INITIAL_THRESHOLD) {
        era_gc.next_gc = ERA_GC_INITIAL_THRESHOLD;
    }
    
    era_gc.stats.collections_performed++;
    
    #ifdef ERA_GC_DEBUG
    size_t bytes_freed = bytes_before - era_gc.bytes_allocated;
    fprintf(stderr, "[GC] Collected %zu bytes, %zu bytes remain, next GC at %zu bytes\n",
            bytes_freed, era_gc.bytes_allocated, era_gc.next_gc);
    #endif
}

/*
 * Allocate memory with GC tracking
 */
void* era_gc_alloc(size_t size, EraObjectType type) {
    // Trigger GC if threshold exceeded
    if (era_gc.enabled && era_gc.bytes_allocated + size > era_gc.next_gc) {
        era_gc_collect();
    }
    
    // Allocate object with header
    size_t total_size = sizeof(EraObject) + size;
    EraObject* obj = (EraObject*)malloc(total_size);
    
    if (!obj) {
        fprintf(stderr, "Error: Memory allocation failed\n");
        return NULL;
    }
    
    // Initialize header
    obj->type = type;
    obj->marked = false;
    obj->tenure = false;
    obj->size = size;
    obj->next = era_gc.first_object;
    
    // Add to object list
    era_gc.first_object = obj;
    
    // Update stats
    era_gc.bytes_allocated += total_size;
    era_gc.stats.objects_allocated++;
    era_gc.stats.bytes_allocated += total_size;
    
    // Return pointer to user data (skip header)
    return get_user_pointer(obj);
}

/*
 * Add a root (local variable or global)
 */
void era_gc_add_root(void** root) {
    if (gc_root_count >= MAX_ROOTS) {
        fprintf(stderr, "Error: GC root stack overflow\n");
        return;
    }
    // Idempotent: the same slot can be re-rooted every loop iteration
    for (int i = 0; i < gc_root_count; i++) {
        if (gc_roots[i] == root) return;
    }
    gc_roots[gc_root_count++] = root;
}

/*
 * Remove a root (when variable goes out of scope)
 */
void era_gc_remove_root(void** root) {
    // Find and remove the root
    for (int i = 0; i < gc_root_count; i++) {
        if (gc_roots[i] == root) {
            // Shift remaining roots down
            for (int j = i; j < gc_root_count - 1; j++) {
                gc_roots[j] = gc_roots[j + 1];
            }
            gc_root_count--;
            return;
        }
    }
}

/*
 * Print GC statistics
 */
void era_gc_print_stats(void) {
    printf("═══════════════════════════════════════\n");
    printf("  Era Garbage Collector Statistics\n");
    printf("═══════════════════════════════════════\n");
    printf("Objects allocated:    %zu\n", era_gc.stats.objects_allocated);
    printf("Objects freed:        %zu\n", era_gc.stats.objects_freed);
    printf("Objects alive:        %zu\n", 
           era_gc.stats.objects_allocated - era_gc.stats.objects_freed);
    printf("Bytes allocated:      %zu\n", era_gc.stats.bytes_allocated);
    printf("Bytes freed:          %zu\n", era_gc.stats.bytes_freed);
    printf("Bytes in use:         %zu\n", era_gc.bytes_allocated);
    printf("GC collections:       %zu\n", era_gc.stats.collections_performed);
    printf("Next GC threshold:    %zu bytes\n", era_gc.next_gc);
    printf("═══════════════════════════════════════\n");
}

/*
 * Enable/disable GC (for debugging)
 */
void era_gc_set_enabled(bool enabled) {
    era_gc.enabled = enabled;
}

/*
 * Force a GC collection (for testing)
 */
void era_gc_force_collect(void) {
    if (era_gc.enabled) {
        era_gc_collect();
    }
}
