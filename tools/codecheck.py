"""Find mistakes in a Python program by reading it, without running it.

Only parses the code (ast and symtable never execute it), so it is safe to
use on model-written programs outside the sandbox.

Finds:
  - syntax errors
  - a variable assigned inside a function (so Python makes it local) but read
    there before it is set: usually a missing `global` line. Crashes with
    UnboundLocalError only when that code runs, which a short test may miss.
  - names that are used but never defined anywhere (NameError when reached)

empty_functions(code) finds functions left with nothing in them (`pass` only): they don't crash, they just
never do anything.

check(code) returns a list of problem strings (empty when nothing was found).
"""
import ast
import builtins
import symtable

BUILTINS = set(dir(builtins)) | {"__file__", "__name__", "__builtins__", "__doc__", "__spec__", "__class__", "WindowsError"}


def check(code, filename="program.py"):
    try:
        tree = ast.parse(code, filename)
        table = symtable.symtable(code, filename, "exec")
    except SyntaxError as e:
        return [f"Line {e.lineno}: syntax error: {e.msg}. Python can't even start the program."]
    problems = []
    module_names = module_level_names(tree, table)
    # Programs that create names on the fly (globals(), exec) can't be checked for undefined names.
    dynamic = any(word in code for word in ("globals()", "exec(", "__dict__", "setattr(sys.modules"))
    star_import = dynamic or any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names)
                      for n in ast.walk(tree))
    functions = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.setdefault((node.name, node.lineno), node)
    for scope in all_scopes(table):
        if scope.get_type() == "function" and (scope.get_name(), scope.get_lineno()) in functions:
            node = functions[(scope.get_name(), scope.get_lineno())]
            problems += read_before_set(node, scope, module_names)
        if not star_import:
            problems += undefined_names(scope, module_names, tree)
    return sorted(set(problems), key=line_number)


def line_number(problem):
    try:
        return int(problem.split(":")[0].split()[-1])
    except ValueError:
        return 0


def all_scopes(table):
    yield table
    for child in table.get_children():
        yield from all_scopes(child)


def module_level_names(tree, table):
    """Names that exist at module level: assigned there, or set by `global x` in a function."""
    names = {s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported()}
    for scope in all_scopes(table):
        if scope.get_type() == "function":
            for s in scope.get_symbols():
                if s.is_declared_global() and s.is_assigned():
                    names.add(s.get_name())
    return names


def own_nodes(func):
    """Every node in the function body, not looking inside nested functions, lambdas or classes."""
    stack = list(func.body)
    while stack:
        node = stack.pop()
        yield node
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            continue                      # its name belongs here; its body is another scope
        stack.extend(ast.iter_child_nodes(node))


def read_before_set(func, scope, module_names):
    """Local names (assigned in this function, no `global`) read before their first assignment."""
    params = set(scope.get_parameters())
    local = {s.get_name() for s in scope.get_symbols()
             if s.is_local() and s.is_assigned() and not s.is_declared_global()
             and not s.is_nonlocal() and s.get_name() not in params}
    if not local:
        return []
    first_set, first_read = {}, {}
    nodes = list(own_nodes(func))
    # Loop variables of comprehensions ([x for x in ...]) are read before they appear to be set,
    # in source order; they are always set when read, so leave them out.
    for node in nodes:
        if isinstance(node, ast.comprehension):
            local -= {n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)}
    aug_targets = {id(n.target) for n in nodes if isinstance(n, ast.AugAssign)}
    for node in nodes:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name in local:
            pos = (node.lineno, node.col_offset)
            first_set[node.name] = min(first_set.get(node.name, pos), pos)
        if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
            pos = (node.lineno, node.col_offset)
            first_read[name] = min(first_read.get(name, pos), pos)
        elif isinstance(node, ast.Name) and node.id in local:
            pos = (node.lineno, node.col_offset)
            if isinstance(node.ctx, ast.Store) and id(node) not in aug_targets:
                end = assignment_end(func, node) or pos
                first_set[node.id] = min(first_set.get(node.id, end), end)
            elif isinstance(node.ctx, ast.Load):
                first_read[node.id] = min(first_read.get(node.id, pos), pos)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar, ast.MatchMapping)):
            name = node.rest if isinstance(node, ast.MatchMapping) else node.name
            if name in local:
                pos = (node.lineno, node.col_offset)
                first_set[name] = min(first_set.get(name, pos), pos)
        elif isinstance(node, (ast.ExceptHandler,)) and node.name in local:
            pos = (node.lineno, node.col_offset)
            first_set[node.name] = min(first_set.get(node.name, pos), pos)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                name = (a.asname or a.name).split(".")[0]
                if name in local:
                    pos = (node.lineno, node.col_offset)
                    first_set[name] = min(first_set.get(name, pos), pos)
    problems = []
    for name, read in first_read.items():
        if name not in local:
            continue
        if name in first_set and first_set[name] <= read:
            continue
        hint = (f" It is also a module-level variable: add `global {name}` as the first line of {func.name}()."
                if name in module_names else " Give it a value before it is used.")
        problems.append(f"Line {read[0]}: in {func.name}(), `{name}` is read before it has a value. "
                        f"Because {func.name}() assigns `{name}`, Python treats it as a local variable "
                        f"of that function, so this crashes with UnboundLocalError when it runs.{hint}")
    return problems


def assignment_end(func, name_node):
    """For `x = <expr>` the value runs first, so the name is set at the end of the statement."""
    for node in own_nodes(func):
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.For, ast.AsyncFor, ast.With, ast.AsyncWith,
                             ast.NamedExpr)):
            targets = (node.targets if isinstance(node, ast.Assign)
                       else [node.target] if isinstance(node, (ast.AnnAssign, ast.For, ast.AsyncFor,
                                                               ast.NamedExpr))
                       else [i.optional_vars for i in node.items if i.optional_vars is not None])
            for t in targets:
                if any(n is name_node for n in ast.walk(t)):
                    if isinstance(node, (ast.For, ast.AsyncFor)):
                        return (node.iter.end_lineno, node.iter.end_col_offset)
                    if isinstance(node, (ast.With, ast.AsyncWith)):
                        return (node.lineno, node.col_offset)
                    value = node.value
                    return (value.end_lineno, value.end_col_offset) if value is not None else None
    return None


def undefined_names(scope, module_names, tree):
    problems = []
    for s in scope.get_symbols():
        name = s.get_name()
        if not s.is_referenced() or name in BUILTINS or name in module_names:
            continue
        if scope.get_type() == "module" or s.is_global():
            if s.is_local() and scope.get_type() != "module":
                continue
            line = first_use(tree, name)
            where = f" in {scope.get_name()}()" if scope.get_type() == "function" else ""
            problems.append(f"Line {line}: `{name}` is used{where} but never defined anywhere in the program "
                            f"(NameError when that line runs).")
    return problems


def first_use(tree, name):
    lines = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == name]
    return min(lines) if lines else 0


if __name__ == "__main__":
    import sys
    found = check(open(sys.argv[1]).read(), sys.argv[1])
    print("\n".join(found) or "No problems found.")
    sys.exit(1 if found else 0)


def base_class_names(code):
    """Names of classes that other classes in this code are built on."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    return {b.id if isinstance(b, ast.Name) else b.attr for n in ast.walk(tree) if isinstance(n, ast.ClassDef)
            for b in n.bases if isinstance(b, (ast.Name, ast.Attribute))}


def empty_functions(code, bases=None):
    """Functions and methods with nothing in them but `pass`, `...` or a docstring.

    The game runs without crashing, so the test passes, but whatever that function should do never happens
    (a basket that never moves, clicks that score nothing). Methods of a class that other classes are built on
    are left out: those may be empty on purpose. Returns problem strings like check().
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    bases = (bases or set()) | base_class_names(code)

    def is_empty(func):
        return all(isinstance(s, ast.Pass) or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))
                   for s in func.body)

    problems = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name in bases:
            continue
        owner = node.name if isinstance(node, ast.ClassDef) else None
        items = node.body if isinstance(node, (ast.ClassDef, ast.Module)) else []
        for item in items:
            if (isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and is_empty(item)
                    and not (item.name.startswith("__") and item.name.endswith("__"))):
                where = f"`{owner}.{item.name}`" if owner else f"`{item.name}`"
                problems.append(f"Line {item.lineno}: {where} has no code in it (only `pass` or a comment), so "
                                f"whatever it should do never happens. Write the code it needs, or remove it and "
                                f"every place that uses it.")
    return sorted(set(problems), key=line_number)
