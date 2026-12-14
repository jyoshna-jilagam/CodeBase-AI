import ast

def parse_python(src: str):
    """Return (symbols, imports). symbol = dict(name,type,start,end,parent,doc)."""
    tree = ast.parse(src)
    syms, imports = [], []
    def visit(node, parent):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                if parent == "module": imports.append(n)
            elif isinstance(n, ast.ClassDef):
                syms.append(dict(name=n.name, type="class", start=n.lineno, end=n.end_lineno, parent=parent, doc=ast.get_docstring(n) or ""))
                visit(n, n.name)
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                is_async = isinstance(n, ast.AsyncFunctionDef)
                t = ("async_method" if is_async else "method") if parent != "module" else ("async_function" if is_async else "function")
                s = min([n.lineno] + [d.lineno for d in n.decorator_list])
                syms.append(dict(name=n.name, type=t, start=s, end=n.end_lineno, parent=parent, doc=ast.get_docstring(n) or ""))
    visit(tree, "module")
    return syms, [ast.unparse(i) for i in imports]
