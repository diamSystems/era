"""
Era Module System
Handles multi-file projects and module resolution
"""

import os
from pathlib import Path
from typing import Dict, List, Set, Optional
from dataclasses import dataclass

from erac.lexer import Lexer
from erac.parser import Parser, Program


@dataclass
class Module:
    """Represents a compiled Era module"""
    name: str
    path: Path
    ast: Program
    dependencies: List[str]  # Names of modules this depends on


class ModuleResolver:
    """Resolves and loads Era modules"""
    
    def __init__(self, root_path: Path):
        self.root_path = root_path
        self.modules: Dict[str, Module] = {}  # name -> Module
        self.search_paths: List[Path] = [root_path]
    
    def add_search_path(self, path: Path):
        """Add a directory to search for modules"""
        if path.is_dir() and path not in self.search_paths:
            self.search_paths.append(path)
    
    def find_module(self, module_name: str, base_path: Optional[Path] = None) -> Optional[Path]:
        """Find a module file by name, supporting relative segments (..)."""
        if module_name.startswith(".."):
            anchor = base_path or self.root_path
            remaining = module_name
            while remaining.startswith('..'):
                anchor = anchor.parent
                remaining = remaining[2:]
                if remaining.startswith('.'):
                    remaining = remaining[1:]
            if not remaining:
                return None
            for part in remaining.split('.'):
                if part:
                    anchor /= part
            candidate = anchor if anchor.suffix == '.era' else anchor.with_suffix('.era')
            return candidate if candidate.exists() else None
        
        for search_path in self.search_paths:
            for candidate_name in [module_name, module_name.lower(), module_name.capitalize(), module_name.upper()]:
                module_file = search_path / f"{candidate_name}.era"
                if module_file.exists():
                    return module_file
        
        return None
    
    def load_module(self, module_name: str, base_path: Optional[Path] = None) -> Module:
        """Load and parse a module"""
        # Check cache
        if module_name in self.modules:
            return self.modules[module_name]
        
        # Find module file
        module_path = self.find_module(module_name, base_path)
        if not module_path:
            raise FileNotFoundError(f"Module '{module_name}' not found in search paths")
        
        # Read and parse
        with open(module_path, 'r') as f:
            source = f.read()
        
        lexer = Lexer(source)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        ast = parser.parse()
        
        # Extract dependencies from imports
        dependencies = [imp.module for imp in ast.imports]
        
        # Create module
        module = Module(
            name=module_name,
            path=module_path,
            ast=ast,
            dependencies=dependencies
        )
        
        # Cache it
        self.modules[module_name] = module
        
        # Recursively load dependencies
        for dep_name in dependencies:
            if dep_name not in self.modules and dep_name != "Backstage":
                self.load_module(dep_name, module_path.parent)
        
        return module
    
    def resolve_all(self, entry_module: str) -> List[Module]:
        """
        Resolve all modules starting from entry point.
        Returns modules in dependency order (dependencies first).
        """
        # Load entry and all its dependencies
        self.load_module(entry_module)
        
        # Topological sort to get correct compilation order
        return self.topological_sort()
    
    def topological_sort(self) -> List[Module]:
        """
        Sort modules in dependency order using Kahn's algorithm.
        Dependencies come before modules that use them.
        """
        # Build in-degree map (count how many modules each module depends on)
        in_degree: Dict[str, int] = {}
        for name, module in self.modules.items():
            # Count dependencies (excluding Backstage)
            deps = [d for d in module.dependencies if d in self.modules]
            in_degree[name] = len(deps)
        
        # Find modules with no dependencies (can be compiled first)
        queue = [name for name, degree in in_degree.items() if degree == 0]
        result = []
        
        while queue:
            # Process module with no remaining dependencies
            name = queue.pop(0)
            module = self.modules[name]
            result.append(module)
            
            # This module is now "compiled", so modules depending on it
            # have one less dependency
            for other_name, other_module in self.modules.items():
                if name in other_module.dependencies:
                    in_degree[other_name] -= 1
                    if in_degree[other_name] == 0:
                        queue.append(other_name)
        
        # Check for cycles
        if len(result) != len(self.modules):
            raise ValueError("Circular dependency detected in modules")
        
        return result


class MultiFileCompiler:
    """Compiles multi-file Era projects"""
    
    def __init__(self, entry_file: Path):
        self.entry_file = entry_file
        self.entry_module_name = entry_file.stem
        self.root_path = entry_file.parent
        self.resolver = ModuleResolver(self.root_path)
    
    def compile(self) -> tuple[List[Module], Program]:
        """
        Compile all modules and return combined AST.
        Returns: (list of modules in order, combined program)
        """
        # Resolve all modules
        modules = self.resolver.resolve_all(self.entry_module_name)
        
        # Combine all ASTs into one program
        all_imports = []
        all_eras = []
        
        for module in modules:
            # Collect imports (deduplicate)
            for imp in module.ast.imports:
                if imp not in all_imports:
                    all_imports.append(imp)
            
            # Collect eras
            all_eras.extend(module.ast.eras)
        
        # Create combined program
        combined = Program(all_imports, all_eras)
        
        return modules, combined
    
    def get_module_info(self) -> Dict[str, List[str]]:
        """Get information about loaded modules"""
        return {
            name: module.dependencies
            for name, module in self.resolver.modules.items()
        }
