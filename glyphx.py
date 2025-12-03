import re
import sys
from typing import List, Any, Dict, Optional, Tuple

# ==========
# LEXER
# ==========

TOKENS = [
    ("NUMBER",   r'\d+(\.\d+)?'),
    ("STRING",   r'"([^"\\]|\\.)*"'),
    ("ACTION",   r'action\b'),
    ("GIVE",     r'give\b'),
    ("WHEN",     r'when\b'),
    ("OTHERWISE",r'otherwise\b'),
    ("END",      r'end\b'),
    ("SHOW",     r'show\b'),
    ("MAKE",     r'make\b'),
    ("FLOW",     r'flow\b'),
    ("REPEAT",   r'repeat\b'),
    ("JUMP",     r'jump\b'),
    ("TO",       r'to\b'),
    ("NUMBER_T", r'number\b'),
    ("EQ",       r'=='),
    ("NE",       r'!='),
    ("LE",       r'<='),
    ("GE",       r'>='),
    ("LT",       r'<'),
    ("GT",       r'>'),
    ("ASSIGN",   r'::'),
    ("PLUS",     r'\+'),
    ("MINUS",    r'-'),
    ("MUL",      r'\*'),
    ("DIV",      r'/'),
    ("LPAREN",   r'\('),
    ("RPAREN",   r'\)'),
    ("COMMA",    r','),
    ("COLON",    r':'),
    ("IDENT",    r'[A-Za-z_][A-Za-z_0-9]*'),
    ("NEWLINE",  r'\n'),
    ("SKIP",     r'[ \t\r]+'),
    ("COMMENT",  r'\#.*'),
]

MASTER_RE = re.compile("|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKENS))

class Token:
    def __init__(self, type_, value, line, col):
        self.type = type_
        self.value = value
        self.line = line
        self.col = col
    def __repr__(self):
        return f"Token({self.type},{self.value!r},{self.line}:{self.col})"

def lex(source: str) -> List[Token]:
    tokens: List[Token] = []
    line = 1
    col = 1
    pos = 0
    while pos < len(source):
        m = MASTER_RE.match(source, pos)
        if not m:
            raise SyntaxError(f"Illegal character at line {line}, col {col}")
        typ = m.lastgroup
        text = m.group(typ)
        if typ == "NEWLINE":
            tokens.append(Token("NEWLINE", "\n", line, col))
            line += 1
            col = 1
        elif typ in ("SKIP", "COMMENT"):
            pass
        else:
            if typ == "STRING":
                text_val = bytes(text[1:-1], "utf-8").decode("unicode_escape")
                tokens.append(Token("STRING", text_val, line, col))
            elif typ == "NUMBER":
                if "." in text:
                    tokens.append(Token("NUMBER", float(text), line, col))
                else:
                    tokens.append(Token("NUMBER", int(text), line, col))
            else:
                tokens.append(Token(typ, text, line, col))
        l = len(text)
        pos += l
        col += l
    tokens.append(Token("EOF", "", line, col))
    return tokens

# ==========
# AST NODES
# ==========

class Node: pass

class Program(Node):
    def __init__(self, items: List[Node]):
        self.items = items

class ActionDef(Node):
    def __init__(self, name: str, params: List[str], body: List[Node]):
        self.name = name
        self.params = params
        self.body = body

class Give(Node):
    def __init__(self, expr: Node):
        self.expr = expr

class Show(Node):
    def __init__(self, expr: Node):
        self.expr = expr

class VarDecl(Node):
    def __init__(self, kind: str, vtype: Optional[str], name: str, expr: Node):
        self.kind = kind
        self.vtype = vtype
        self.name = name
        self.expr = expr

class Assign(Node):
    def __init__(self, name: str, expr: Node):
        self.name = name
        self.expr = expr

class WhenStmt(Node):
    def __init__(self, cond: Node, then_body: List[Node], else_body: List[Node]):
        self.cond = cond
        self.then_body = then_body
        self.else_body = else_body

class Repeat(Node):
    def __init__(self, cond: Node, body: List[Node]):
        self.cond = cond
        self.body = body

class RepeatTimes(Node):
    def __init__(self, count_expr: Node, body: List[Node]):
        self.count_expr = count_expr
        self.body = body

class Label(Node):
    def __init__(self, name: str):
        self.name = name

class JumpWhen(Node):
    def __init__(self, label: str, cond: Node):
        self.label = label
        self.cond = cond

class BinOp(Node):
    def __init__(self, op: str, left: Node, right: Node):
        self.op = op
        self.left = left
        self.right = right

class UnaryOp(Node):
    def __init__(self, op: str, operand: Node):
        self.op = op
        self.operand = operand

class Literal(Node):
    def __init__(self, value: Any):
        self.value = value

class Var(Node):
    def __init__(self, name: str):
        self.name = name

class FuncCall(Node):
    def __init__(self, name: str, args: List[Node]):
        self.name = name
        self.args = args

# ==========
# PARSER
# ==========

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def current(self) -> Token:
        return self.tokens[self.pos]

    def match(self, *types) -> bool:
        return self.current().type in types

    def eat(self, *types) -> Token:
        if not self.match(*types):
            raise SyntaxError(f"Expected {types}, got {self.current()}")
        tok = self.current()
        self.pos += 1
        return tok

    def optional_newlines(self):
        while self.match("NEWLINE"):
            self.eat("NEWLINE")

    def parse(self) -> Program:
        items: List[Node] = []
        self.optional_newlines()
        while not self.match("EOF"):
            if self.match("ACTION"):
                items.append(self.action_def())
            else:
                items.append(self.statement())
            self.optional_newlines()
        return Program(items)

    def action_def(self) -> ActionDef:
        self.eat("ACTION")
        name = self.eat("IDENT").value
        self.eat("LPAREN")
        params: List[str] = []
        if self.match("IDENT"):
            params.append(self.eat("IDENT").value)
            while self.match("COMMA"):
                self.eat("COMMA")
                params.append(self.eat("IDENT").value)
        self.eat("RPAREN")
        self.optional_newlines()
        body: List[Node] = []
        while not self.match("END"):
            body.append(self.statement())
            self.optional_newlines()
        self.eat("END")
        return ActionDef(name, params, body)

    def statement(self) -> Node:
        if self.match("GIVE"):
            self.eat("GIVE")
            expr = self.expr()
            return Give(expr)

        if self.match("SHOW"):
            self.eat("SHOW")
            expr = self.expr()
            return Show(expr)

        if self.match("MAKE"):
            self.eat("MAKE")
            vtype = None
            if self.match("NUMBER_T"):
                vtype = self.eat("NUMBER_T").value
            name = self.eat("IDENT").value
            self.eat("ASSIGN")
            expr = self.expr()
            return VarDecl("make", vtype, name, expr)

        if self.match("FLOW"):
            self.eat("FLOW")
            name = self.eat("IDENT").value
            self.eat("ASSIGN")
            expr = self.expr()
            return VarDecl("flow", None, name, expr)

        if self.match("REPEAT"):
            return self.repeat_stmt()

        if self.match("WHEN"):
            return self.when_stmt()

        if self.match("IDENT") and self.tokens[self.pos+1].type == "COLON":
            label_name = self.eat("IDENT").value
            self.eat("COLON")
            return Label(label_name)

        if self.match("JUMP"):
            return self.jump_when()

        # assignment: name :: expr
        if self.match("IDENT") and self.tokens[self.pos+1].type == "ASSIGN":
            name = self.eat("IDENT").value
            self.eat("ASSIGN")
            expr = self.expr()
            return Assign(name, expr)

        # fallback: expression statement (e.g. function call)
        expr = self.expr()
        return expr

    def when_stmt(self) -> WhenStmt:
        self.eat("WHEN")
        cond = self.expr()
        self.optional_newlines()
        then_body: List[Node] = []
        while not self.match("OTHERWISE"):
            if self.match("END"):
                break
            then_body.append(self.statement())
            self.optional_newlines()
        self.eat("OTHERWISE")
        self.optional_newlines()
        else_body: List[Node] = []
        while not self.match("END"):
            else_body.append(self.statement())
            self.optional_newlines()
        self.eat("END")
        return WhenStmt(cond, then_body, else_body)

    def repeat_stmt(self) -> Node:
        self.eat("REPEAT")
        count_or_cond = self.expr()
        if self.match("IDENT") and self.current().value == "times":
            self.eat("IDENT")  # 'times'
            self.optional_newlines()
            body: List[Node] = []
            while not self.match("END"):
                body.append(self.statement())
                self.optional_newlines()
            self.eat("END")
            return RepeatTimes(count_or_cond, body)
        cond = count_or_cond
        self.optional_newlines()
        body: List[Node] = []
        while not self.match("END"):
            body.append(self.statement())
            self.optional_newlines()
        self.eat("END")
        return Repeat(cond, body)

    def jump_when(self) -> JumpWhen:
        self.eat("JUMP")
        self.eat("TO")
        label = self.eat("IDENT").value
        self.eat("WHEN")
        cond = self.expr()
        return JumpWhen(label, cond)

    # ---- expressions ----

    def expr(self) -> Node:
        return self.compare()

    def compare(self) -> Node:
        node = self.term()
        while self.match("EQ","NE","LT","GT","LE","GE"):
            op_tok = self.eat("EQ","NE","LT","GT","LE","GE")
            op_map = {
                "EQ":"==","NE":"!=",
                "LT":"<","GT":">","LE":"<=","GE":">="
            }
            op = op_map[op_tok.type]
            right = self.term()
            node = BinOp(op, node, right)
        return node

    def term(self) -> Node:
        node = self.factor()
        while self.match("PLUS","MINUS"):
            op_tok = self.eat("PLUS","MINUS")
            op = "+" if op_tok.type=="PLUS" else "-"
            right = self.factor()
            node = BinOp(op, node, right)
        return node

    def factor(self) -> Node:
        node = self.unary()
        while self.match("MUL","DIV"):
            op_tok = self.eat("MUL","DIV")
            op = "*" if op_tok.type=="MUL" else "/"
            right = self.unary()
            node = BinOp(op, node, right)
        return node

    def unary(self) -> Node:
        if self.match("PLUS","MINUS"):
            op_tok = self.eat("PLUS","MINUS")
            op = "+" if op_tok.type=="PLUS" else "-"
            operand = self.unary()
            return UnaryOp(op, operand)
        return self.primary()

    def primary(self) -> Node:
        tok = self.current()
        if tok.type == "NUMBER":
            self.eat("NUMBER")
            return Literal(tok.value)
        if tok.type == "STRING":
            self.eat("STRING")
            return Literal(tok.value)
        if tok.type == "IDENT":
            # function call: name(arg1, arg2, ...)
            if self.tokens[self.pos+1].type == "LPAREN":
                name = self.eat("IDENT").value
                self.eat("LPAREN")
                args: List[Node] = []
                if not self.match("RPAREN"):
                    args.append(self.expr())
                    while self.match("COMMA"):
                        self.eat("COMMA")
                        args.append(self.expr())
                self.eat("RPAREN")
                return FuncCall(name, args)
            # otherwise variable
            name = self.eat("IDENT").value
            return Var(name)
        if tok.type == "LPAREN":
            self.eat("LPAREN")
            node = self.expr()
            self.eat("RPAREN")
            return node
        raise SyntaxError(f"Unexpected token {tok}")

# ==========
# SEMANTIC ANALYSIS
# ==========

class SymbolTable:
    def __init__(self, parent=None):
        self.parent = parent
        self.vars: Dict[str, str] = {}
        self.labels: Dict[str, None] = {}
    def declare_var(self, name, vtype):
        if name in self.vars:
            raise Exception(f"Semantic error: duplicate variable '{name}'")
        self.vars[name] = vtype
    def use_var(self, name):
        if name in self.vars:
            return self.vars[name]
        if self.parent:
            return self.parent.use_var(name)
        raise Exception(f"Semantic error: undeclared variable '{name}'")
    def declare_label(self, name):
        if name in self.labels:
            raise Exception(f"Semantic error: duplicate label '{name}'")
        self.labels[name] = None
    def has_label(self, name):
        if name in self.labels:
            return True
        if self.parent:
            return self.parent.has_label(name)
        return False

class FuncInfo:
    def __init__(self, name: str, params: List[str]):
        self.name = name
        self.params = params

class SemanticAnalyzer:
    def __init__(self, prog: Program):
        self.prog = prog
        self.globals = SymbolTable()
        self.functions: Dict[str, FuncInfo] = {}

    def analyze(self):
        for item in self.prog.items:
            if isinstance(item, ActionDef):
                if item.name in self.functions:
                    raise Exception(f"Semantic error: duplicate function '{item.name}'")
                self.functions[item.name] = FuncInfo(item.name, item.params)
        self.analyze_block(self.prog.items, self.globals, None)
        for item in self.prog.items:
            if isinstance(item, ActionDef):
                fscope = SymbolTable(self.globals)
                for p in item.params:
                    fscope.declare_var(p, "number")
                self.analyze_block(item.body, fscope, item)

    def analyze_block(self, stmts: List[Node], scope: SymbolTable, func: Optional[ActionDef]):
        for s in stmts:
            if isinstance(s, Label):
                scope.declare_label(s.name)
        for s in stmts:
            self.analyze_stmt(s, scope, func)

    def analyze_stmt(self, node: Node, scope: SymbolTable, func: Optional[ActionDef]):
        if isinstance(node, VarDecl):
            vtype = node.vtype or "unknown"
            scope.declare_var(node.name, vtype)
            self.analyze_expr(node.expr, scope)
        elif isinstance(node, Assign):
            scope.use_var(node.name)
            self.analyze_expr(node.expr, scope)
        elif isinstance(node, Show):
            self.analyze_expr(node.expr, scope)
        elif isinstance(node, Give):
            if func is None:
                raise Exception("Semantic error: 'give' used outside of action")
            self.analyze_expr(node.expr, scope)
        elif isinstance(node, WhenStmt):
            self.analyze_expr(node.cond, scope)
            self.analyze_block(node.then_body, SymbolTable(scope), func)
            self.analyze_block(node.else_body, SymbolTable(scope), func)
        elif isinstance(node, Repeat):
            self.analyze_expr(node.cond, scope)
            self.analyze_block(node.body, SymbolTable(scope), func)
        elif isinstance(node, RepeatTimes):
            self.analyze_expr(node.count_expr, scope)
            self.analyze_block(node.body, SymbolTable(scope), func)
        elif isinstance(node, Label):
            pass
        elif isinstance(node, JumpWhen):
            if not scope.has_label(node.label):
                raise Exception(f"Semantic error: unknown label '{node.label}'")
            self.analyze_expr(node.cond, scope)
        elif isinstance(node, FuncCall):
            self._check_call(node, scope)
        else:
            self.analyze_expr(node, scope)

    def _check_call(self, node: FuncCall, scope: SymbolTable):
        if node.name not in self.functions:
            raise Exception(f"Semantic error: unknown function '{node.name}'")
        finfo = self.functions[node.name]
        if len(node.args) != len(finfo.params):
            raise Exception(
                f"Semantic error: function '{node.name}' expects "
                f"{len(finfo.params)} args but got {len(node.args)}"
            )
        for a in node.args:
            self.analyze_expr(a, scope)

    def analyze_expr(self, node: Node, scope: SymbolTable):
        if isinstance(node, Literal):
            return
        if isinstance(node, Var):
            scope.use_var(node.name)
        elif isinstance(node, UnaryOp):
            self.analyze_expr(node.operand, scope)
        elif isinstance(node, BinOp):
            self.analyze_expr(node.left, scope)
            self.analyze_expr(node.right, scope)
        elif isinstance(node, FuncCall):
            self._check_call(node, scope)

# ==========
# IR
# ==========

class Instr:
    def __init__(self, op, a=None, b=None, c=None, d=None):
        self.op = op
        self.a = a
        self.b = b
        self.c = c
        self.d = d
    def __repr__(self):
        parts = [self.op]
        for x in (self.a, self.b, self.c, self.d):
            if x is not None:
                parts.append(repr(x))
        return " ".join(parts)

class IRGen:
    def __init__(self, functions: Dict[str, FuncInfo]):
        self.code: List[Instr] = []
        self.temp_counter = 0
        self.label_counter = 0
        self.functions = functions
        self.func_param_map: Dict[str, List[str]] = {
            name: fi.params for name, fi in functions.items()
        }

    def new_temp(self):
        t = f"_t{self.temp_counter}"
        self.temp_counter += 1
        return t

    def new_label(self, base="L"):
        l = f"{base}{self.label_counter}"
        self.label_counter += 1
        return l

    def gen_program(self, prog: Program):
        self.code.append(Instr("FUNC", "main", 0))
        for item in prog.items:
            if not isinstance(item, ActionDef):
                self.gen_stmt(item, "main")
        self.code.append(Instr("RET", None))
        self.code.append(Instr("ENDFUNC", "main"))
        for item in prog.items:
            if isinstance(item, ActionDef):
                self.gen_function(item)
        return self.code

    def gen_function(self, fn: ActionDef):
        self.code.append(Instr("FUNC", fn.name, len(fn.params)))
        for idx, pname in enumerate(fn.params):
            self.code.append(Instr("LOAD_ARG", pname, idx))
        for s in fn.body:
            self.gen_stmt(s, fn.name)
        self.code.append(Instr("RET", 0))
        self.code.append(Instr("ENDFUNC", fn.name))

    def gen_stmt(self, node: Node, func_name: str):
        if isinstance(node, Show):
            v = self.gen_expr(node.expr, func_name)
            self.code.append(Instr("PRINT", v))
        elif isinstance(node, VarDecl):
            v = self.gen_expr(node.expr, func_name)
            self.code.append(Instr("STORE", node.name, v))
        elif isinstance(node, Assign):
            v = self.gen_expr(node.expr, func_name)
            self.code.append(Instr("STORE", node.name, v))
        elif isinstance(node, WhenStmt):
            self.gen_when(node, func_name)
        elif isinstance(node, Repeat):
            self.gen_repeat(node, func_name)
        elif isinstance(node, RepeatTimes):
            self.gen_repeat_times(node, func_name)
        elif isinstance(node, Label):
            self.code.append(Instr("LABEL", f"{func_name}:{node.name}"))
        elif isinstance(node, JumpWhen):
            condv = self.gen_expr(node.cond, func_name)
            self.code.append(Instr("JMP_IF", condv, f"{func_name}:{node.label}"))
        elif isinstance(node, Give):
            v = self.gen_expr(node.expr, func_name)
            self.code.append(Instr("RET", v))
        else:
            self.gen_expr(node, func_name)

    def gen_when(self, node: WhenStmt, func_name: str):
        else_label = self.new_label(f"{func_name}:else")
        end_label = self.new_label(f"{func_name}:endw")
        condv = self.gen_expr(node.cond, func_name)
        self.code.append(Instr("JMP_IF_FALSE", condv, else_label))
        for s in node.then_body:
            self.gen_stmt(s, func_name)
        self.code.append(Instr("JMP", end_label))
        self.code.append(Instr("LABEL", else_label))
        for s in node.else_body:
            self.gen_stmt(s, func_name)
        self.code.append(Instr("LABEL", end_label))

    def gen_repeat(self, node: Repeat, func_name: str):
        start_label = self.new_label(f"{func_name}:loop")
        end_label = self.new_label(f"{func_name}:endloop")
        self.code.append(Instr("LABEL", start_label))
        condv = self.gen_expr(node.cond, func_name)
        self.code.append(Instr("JMP_IF_FALSE", condv, end_label))
        for s in node.body:
            self.gen_stmt(s, func_name)
        self.code.append(Instr("JMP", start_label))
        self.code.append(Instr("LABEL", end_label))

    def gen_repeat_times(self, node: RepeatTimes, func_name: str):
        count_temp = self.gen_expr(node.count_expr, func_name)
        counter_var = self.new_temp()
        zero_temp = self.new_temp()
        self.code.append(Instr("LOAD_CONST", zero_temp, 0))
        self.code.append(Instr("STORE", counter_var, zero_temp))
        start_label = self.new_label(f"{func_name}:looptimes")
        end_label = self.new_label(f"{func_name}:endlooptimes")
        self.code.append(Instr("LABEL", start_label))
        cond_temp = self.new_temp()
        self.code.append(Instr("BINOP", cond_temp, "<", counter_var, count_temp))
        self.code.append(Instr("JMP_IF_FALSE", cond_temp, end_label))
        for s in node.body:
            self.gen_stmt(s, func_name)
        one_temp = self.new_temp()
        self.code.append(Instr("LOAD_CONST", one_temp, 1))
        sum_temp = self.new_temp()
        self.code.append(Instr("BINOP", sum_temp, "+", counter_var, one_temp))
        self.code.append(Instr("STORE", counter_var, sum_temp))
        self.code.append(Instr("JMP", start_label))
        self.code.append(Instr("LABEL", end_label))

    def gen_expr(self, node: Node, func_name: str):
        if isinstance(node, Literal):
            t = self.new_temp()
            self.code.append(Instr("LOAD_CONST", t, node.value))
            return t
        if isinstance(node, Var):
            t = self.new_temp()
            self.code.append(Instr("LOAD", t, node.name))
            return t
        if isinstance(node, UnaryOp):
            v = self.gen_expr(node.operand, func_name)
            t = self.new_temp()
            if node.op == "-":
                self.code.append(Instr("NEG", t, v))
            else:
                self.code.append(Instr("MOV", t, v))
            return t
        if isinstance(node, BinOp):
            left = self.gen_expr(node.left, func_name)
            right = self.gen_expr(node.right, func_name)
            t = self.new_temp()
            self.code.append(Instr("BINOP", t, node.op, left, right))
            return t
        if isinstance(node, FuncCall):
            arg_temps = []
            for a in node.args:
                av = self.gen_expr(a, func_name)
                arg_temps.append(av)
            for av in arg_temps:
                self.code.append(Instr("ARG", av))
            t = self.new_temp()
            self.code.append(Instr("CALL", t, node.name, len(arg_temps)))
            return t
        raise RuntimeError(f"Unknown expr node {node}")

# ==========
# OPTIMIZATION
# ==========

def optimize_ir(code: List[Instr]) -> List[Instr]:
    consts: Dict[str, Any] = {}
    used: Dict[str, bool] = {}
    for ins in code:
        for v in (ins.a, ins.b, ins.c, ins.d):
            if isinstance(v, str) and v.startswith("_t"):
                used[v] = used.get(v, False) or (ins.op != "LOAD_CONST")
    new_code: List[Instr] = []
    for ins in code:
        if ins.op == "LOAD_CONST":
            consts[ins.a] = ins.b
            if ins.a.startswith("_t") and not used.get(ins.a, False):
                continue
        elif ins.op == "BINOP":
            dst, op, l, r = ins.a, ins.b, ins.c, ins.d
            if l in consts and r in consts:
                lv, rv = consts[l], consts[r]
                val = eval(f"{lv}{op}{rv}")
                new_code.append(Instr("LOAD_CONST", dst, val))
                consts[dst] = val
                continue
        new_code.append(ins)
    return new_code

# ==========
# VM
# ==========

class Frame:
    def __init__(self, name, ret_ip, ret_target=None):
        self.name = name
        self.vars: Dict[str, Any] = {}
        self.ret_ip = ret_ip
        self.ret_target = ret_target
        self.arg_stack: List[Any] = []

class VM:
    def __init__(self, code: List[Instr]):
        self.code = code
        self.ip = 0
        self.stack: List[Frame] = []
        self.current = Frame("main", -1)
        self.labels: Dict[str, int] = {}
        self.func_starts: Dict[str, int] = {}
        self.outputs: List[str] = []
        self.build_indices()

    def build_indices(self):
        for i, ins in enumerate(self.code):
            if ins.op == "LABEL":
                self.labels[ins.a] = i
            elif ins.op == "FUNC":
                self.func_starts[ins.a] = i

    def lookup(self, name: str):
        if name in self.current.vars:
            return self.current.vars[name]
        for f in reversed(self.stack):
            if name in f.vars:
                return f.vars[name]
        raise RuntimeError(f"Runtime error: variable '{name}' not found")

    def run(self):
        try:
            self.ip = self.func_starts.get("main", 0) + 1
            while 0 <= self.ip < len(self.code):
                ins = self.code[self.ip]
                self.ip += 1
                op = ins.op

                if op == "FUNC":
                    if ins.a != "main":
                        while self.ip < len(self.code) and self.code[self.ip].op != "ENDFUNC":
                            self.ip += 1
                        if self.ip < len(self.code):
                            self.ip += 1
                    continue

                if op == "ENDFUNC":
                    if not self.stack:
                        break
                    ret_frame = self.current
                    caller = self.stack.pop()
                    self.current = caller
                    if ret_frame.ret_target is not None:
                        self.current.vars[ret_frame.ret_target] = None
                    self.ip = caller.ret_ip
                    continue

                elif op == "LOAD_CONST":
                    self.current.vars[ins.a] = ins.b

                elif op == "LOAD":
                    self.current.vars[ins.a] = self.lookup(ins.b)

                elif op == "MOV":
                    self.current.vars[ins.a] = self.current.vars[ins.b]

                elif op == "NEG":
                    self.current.vars[ins.a] = -self.current.vars[ins.b]

                elif op == "BINOP":
                    dst, op_sym, l, r = ins.a, ins.b, ins.c, ins.d
                    lv = self.lookup(l)
                    rv = self.lookup(r)
                    try:
                        if op_sym == "+":
                            self.current.vars[dst] = lv + rv
                        elif op_sym == "-":
                            self.current.vars[dst] = lv - rv
                        elif op_sym == "*":
                            self.current.vars[dst] = lv * rv
                        elif op_sym == "/":
                            self.current.vars[dst] = lv / rv
                        elif op_sym == "<":
                            self.current.vars[dst] = lv < rv
                        elif op_sym == ">":
                            self.current.vars[dst] = lv > rv
                        elif op_sym == "<=":
                            self.current.vars[dst] = lv <= rv
                        elif op_sym == ">=":
                            self.current.vars[dst] = lv >= rv
                        elif op_sym == "==":
                            self.current.vars[dst] = lv == rv
                        elif op_sym == "!=":
                            self.current.vars[dst] = lv != rv
                        else:
                            raise RuntimeError(f"Unknown binop {op_sym}")
                    except Exception as e:
                        raise RuntimeError(f"Runtime error in BINOP {op_sym}: {e}")

                elif op == "STORE":
                    name, src = ins.a, ins.b
                    self.current.vars[name] = self.current.vars[src]

                elif op == "PRINT":
                    vname = ins.a
                    val = self.lookup(vname)
                    s = str(val)
                    print(s)
                    self.outputs.append(s)

                elif op == "LABEL":
                    continue

                elif op == "JMP":
                    self.ip = self.labels[ins.a]

                elif op == "JMP_IF":
                    condv, label = ins.a, ins.b
                    if self.lookup(condv):
                        self.ip = self.labels[label]

                elif op == "JMP_IF_FALSE":
                    condv, label = ins.a, ins.b
                    if not self.lookup(condv):
                        self.ip = self.labels[label]

                elif op == "LOAD_ARG":
                    pname, idx = ins.a, ins.b
                    vals = self.current.arg_stack
                    if idx < len(vals):
                        self.current.vars[pname] = vals[idx]

                elif op == "ARG":
                    val = self.lookup(ins.a)
                    self.current.arg_stack.append(val)

                elif op == "CALL":
                    res_name, fname, argc = ins.a, ins.b, ins.c
                    if fname not in self.func_starts:
                        raise RuntimeError(f"Runtime error: unknown function '{fname}'")
                    ret_ip = self.ip
                    new_ip = self.func_starts[fname] + 1
                    new_frame = Frame(fname, ret_ip, res_name)
                    args = self.current.arg_stack[-argc:]
                    self.current.arg_stack = self.current.arg_stack[:-argc]
                    new_frame.arg_stack = list(args)
                    self.stack.append(self.current)
                    self.current = new_frame
                    self.ip = new_ip

                elif op == "RET":
                    v = ins.a
                    if self.stack:
                        callee = self.current
                        caller = self.stack.pop()
                        if v is None:
                            ret_val = None
                        elif isinstance(v, str):
                            ret_val = callee.vars.get(v, v)
                        else:
                            ret_val = v
                        if callee.ret_target is not None:
                            caller.vars[callee.ret_target] = ret_val
                        self.current = caller
                        self.ip = callee.ret_ip
                    else:
                        return

                else:
                    raise RuntimeError(f"Runtime error: unknown opcode '{op}'")
        except RuntimeError as e:
            print(e)

# ==========
# DRIVER
# ==========

def compile_and_run(src: str, show_ir: bool=False):
    try:
        tokens = lex(src)
    except SyntaxError as e:
        print(f"Lexical error: {e}")
        return []
    parser = Parser(tokens)
    try:
        prog = parser.parse()
    except SyntaxError as e:
        print(f"Syntax error: {e}")
        return []
    sem = SemanticAnalyzer(prog)
    try:
        sem.analyze()
    except Exception as e:
        print(e)
        return []
    irgen = IRGen(sem.functions)
    code = irgen.gen_program(prog)
    code = optimize_ir(code)
    if show_ir:
        print("IR:")
        for ins in code:
            print(" ", ins)
    vm = VM(code)
    vm.run()
    return vm.outputs

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python glyphx.py <file.gx>")
        sys.exit(1)
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        src = f.read()
    compile_and_run(src)
