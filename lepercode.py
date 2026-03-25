#!/usr/bin/env python3
"""
Leper Language Interpreter — Advanced Edition
Syntax inspired by Luau (Roblox), extended with full language features.
File extension: .leper or .lpr

New in this version:
  • Multi-assignment / tuple unpacking:  local a, b, c = 1, 2, 3
  • Augmented assignment:  x += 1  x -= 2  x *= 3  x //= 2  x **= 2
  • Break / continue in loops
  • Generic for-in:  for k, v in pairs(t) do ... end
  • String indexing / slicing:  s[1]  s[1:3]
  • Table / list indexing + slice notation
  • Table methods:  table.insert / table.remove / table.sort / table.len / table.keys / table.values / table.copy / table.merge
  • String methods as method calls:  s:len()  s:upper()  s:sub(1,3)  s:split(",")  s:find("x")  s:replace("a","b")  s:trim()  s:startswith("x")  s:endswith("x")
  • Integer division operator  //
  • Power operator  **
  • Bitwise operators  &  |  ^  ~  <<  >>
  • Lambda / anonymous functions:  local f = function(x) return x * 2 end
  • First-class functions, closures, variadic  ...
  • Multiple return values
  • Ternary expression:  x if cond else y
  • Null coalescing:  a ?? b
  • Error handling:  try ... catch e ... end
  • Class / OOP:  class Animal ... method ... end  + inheritance
  • Decorators:  @decorator  function foo() ... end
  • Import / export
  • Standard library:  math  string  table  io  os  json  random
  • assert / error / pcall / xpcall
  • Coroutines:  coroutine.create / resume / yield / status
  • Iterators:  pairs / ipairs / range
  • Comprehension-style table construction via table.map / table.filter / table.reduce
  • #table  length operator
  • typeof operator
  • Globals:  _G
  • REPL improvements
"""

import re
import sys
import os
import math
import json
import random
import time
import threading
import traceback
try:
    import tkinter as tk
    from tkinter import font as tkfont
    _TK_AVAILABLE = True
except ImportError:
    _TK_AVAILABLE = False
import copy
from typing import Any, List, Optional, Tuple

# ─────────────────────────────────────────────────────────────────────────────
# TOKENS
# ─────────────────────────────────────────────────────────────────────────────

TOKEN_PATTERNS = [
    # Literals
    ('MULTILINE_STRING', r'\[\[[\s\S]*?\]\]'),
    ('NUMBER',    r'0[xX][0-9a-fA-F]+|0[bB][01]+|\d+(\.\d+)?([eE][+-]?\d+)?'),
    ('STRING',    r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\''),
    ('BOOL',      r'\b(true|false)\b'),
    ('NIL',       r'\bnull\b'),
    # Comments (must come before operators)
    ('COMMENT_ML', r'--\[\[[\s\S]*?\]\]'),
    ('COMMENT',   r'--[^\n]*'),
    # Keywords (order matters — longer keywords first)
    ('AND',       r'\band\b'),
    ('OR',        r'\bor\b'),
    ('NOT',       r'\bnot\b'),
    ('IF',        r'\bif\b'),
    ('THEN',      r'\bthen\b'),
    ('ELSEIF',    r'\belseif\b'),
    ('ELSE',      r'\belse\b'),
    ('END',       r'\bend\b'),
    ('WHILE',     r'\bwhile\b'),
    ('DO',        r'\bdo\b'),
    ('FOR',       r'\bfor\b'),
    ('IN',        r'\bin\b'),
    ('REPEAT',    r'\brepeat\b'),
    ('UNTIL',     r'\buntil\b'),
    ('FUNCTION',  r'\bfunction\b'),
    ('RETURN',    r'\breturn\b'),
    ('LOCAL',     r'\blocal\b'),
    ('PRINT',     r'\bprint\b'),
    ('BREAK',     r'\bbreak\b'),
    ('CONTINUE',  r'\bcontinue\b'),
    ('TRY',       r'\btry\b'),
    ('CATCH',     r'\bcatch\b'),
    ('FINALLY',   r'\bfinally\b'),
    ('THROW',     r'\bthrow\b'),
    ('CLASS',     r'\bclass\b'),
    ('EXTENDS',   r'\bextends\b'),
    ('SELF',      r'\bself\b'),
    ('SUPER',     r'\bsuper\b'),
    ('NEW',       r'\bnew\b'),
    ('IMPORT',    r'\bimport\b'),
    ('FROM',      r'\bfrom\b'),
    ('EXPORT',    r'\bexport\b'),
    ('TYPEOF',    r'\btypeof\b'),
    ('INSTANCEOF', r'\binstanceof\b'),
    ('NAME',      r'[a-zA-Z_][a-zA-Z0-9_]*'),
    # Multi-char operators (order matters)
    ('DOTDOTDOT', r'\.\.\.'),
    ('DOTDOT',    r'\.\.'),
    ('DOT',       r'\.'),
    ('COLON',     r':'),
    ('SEMICOLON', r';'),
    ('LBRACE',    r'\{'),
    ('RBRACE',    r'\}'),
    ('LBRACKET',  r'\['),
    ('RBRACKET',  r'\]'),
    ('DSTAR_EQ',  r'\*\*='),
    ('DSLASH_EQ', r'//='),
    ('DSTAR',     r'\*\*'),
    ('DSLASH',    r'//'),
    ('LSHIFT',    r'<<'),
    ('RSHIFT',    r'>>'),
    ('NULLCOAL',  r'\?\?'),
    ('QMARK',     r'\?'),
    ('EQ',        r'=='),
    ('NEQ',       r'~='),
    ('NEQ2',      r'!='),
    ('LTE',       r'<='),
    ('GTE',       r'>='),
    ('PLUS_EQ',   r'\+='),
    ('MINUS_EQ',  r'-='),
    ('STAR_EQ',   r'\*='),
    ('SLASH_EQ',  r'/='),
    ('PERCENT_EQ',r'%='),
    ('ARROW',     r'->'),
    ('LT',        r'<'),
    ('GT',        r'>'),
    ('ASSIGN',    r'='),
    ('PLUS',      r'\+'),
    ('MINUS',     r'-'),
    ('STAR',      r'\*'),
    ('SLASH',     r'/'),
    ('PERCENT',   r'%'),
    ('AMP',       r'&'),
    ('PIPE',      r'\|'),
    ('CARET',     r'\^'),
    ('TILDE',     r'~'),
    ('HASH',      r'#'),
    ('AT',        r'@'),
    ('LPAREN',    r'\('),
    ('RPAREN',    r'\)'),
    ('COMMA',     r','),
    ('NEWLINE',   r'\n'),
    ('SKIP',      r'[ \t\r]+'),
]

_MASTER_RE = re.compile('|'.join(f'(?P<{name}>{pat})' for name, pat in TOKEN_PATTERNS))

class Token:
    __slots__ = ('type', 'value', 'line', 'col')
    def __init__(self, type_: str, value: Any, line: int, col: int = 0):
        self.type = type_; self.value = value; self.line = line; self.col = col
    def __repr__(self):
        return f'Token({self.type}, {self.value!r}, line={self.line})'

def _unescape(s: str) -> str:
    # Only unescape if the string actually contains backslash escapes
    if '\\' not in s:
        return s
    try:
        # Handle Lua-style decimal escapes (\27, \10, etc.) BEFORE unicode_escape,
        # which would misinterpret them as octal. \27 in Lua = ESC (decimal 27 = 0x1B).
        def _replace_decimal(m):
            return chr(int(m.group(1)))
        s = re.sub(r'(?<!\\)\\(\d+)', _replace_decimal, s)
        return s.encode('raw_unicode_escape').decode('unicode_escape')
    except (UnicodeDecodeError, ValueError):
        return s

def tokenize(code: str) -> List[Token]:
    tokens: List[Token] = []
    line = 1
    line_start = 0
    for m in _MASTER_RE.finditer(code):
        kind = m.lastgroup
        value = m.group()
        col = m.start() - line_start
        if kind in ('SKIP', 'COMMENT', 'COMMENT_ML'):
            if '\n' in value:
                line += value.count('\n')
                line_start = m.start() + value.rfind('\n') + 1
        elif kind == 'NEWLINE':
            line += 1
            line_start = m.end()
        elif kind == 'NUMBER':
            raw = value
            if raw.startswith('0x') or raw.startswith('0X'):
                tokens.append(Token(kind, int(raw, 16), line, col))
            elif raw.startswith('0b') or raw.startswith('0B'):
                tokens.append(Token(kind, int(raw, 2), line, col))
            elif '.' in raw or 'e' in raw or 'E' in raw:
                tokens.append(Token(kind, float(raw), line, col))
            else:
                tokens.append(Token(kind, int(raw), line, col))
        elif kind == 'STRING':
            inner = value[1:-1]
            try:
                inner = _unescape(inner)
            except Exception:
                pass
            tokens.append(Token(kind, inner, line, col))
        elif kind == 'MULTILINE_STRING':
            tokens.append(Token('STRING', value[2:-2], line, col))
        elif kind == 'BOOL':
            tokens.append(Token(kind, value == 'true', line, col))
        elif kind == 'NIL':
            tokens.append(Token(kind, None, line, col))
        elif kind == 'NULLCOAL':
            tokens.append(Token('NULLCOAL', value, line, col))
        elif kind in ('QMARK',):
            tokens.append(Token(kind, value, line, col))
        elif kind == 'NEQ2':
            tokens.append(Token('NEQ', value, line, col))
        else:
            tokens.append(Token(kind, value, line, col))
    tokens.append(Token('EOF', None, line, 0))
    return tokens

# ─────────────────────────────────────────────────────────────────────────────
# AST NODES
# ─────────────────────────────────────────────────────────────────────────────

class Node:
    __slots__ = ('line',)
    def __init__(self, line=0): self.line = line

class NumberNode(Node):
    __slots__ = ('value', 'line')
    def __init__(self, value, line=0): self.value = value; self.line = line

class StringNode(Node):
    __slots__ = ('value', 'line')
    def __init__(self, value, line=0): self.value = value; self.line = line

class BoolNode(Node):
    __slots__ = ('value', 'line')
    def __init__(self, value, line=0): self.value = value; self.line = line

class NilNode(Node):
    __slots__ = ('line',)
    def __init__(self, line=0): self.line = line

class VarArgNode(Node):
    __slots__ = ('line',)
    def __init__(self, line=0): self.line = line

class NameNode(Node):
    __slots__ = ('name', 'line')
    def __init__(self, name, line=0): self.name = name; self.line = line

class BinOpNode(Node):
    __slots__ = ('left', 'op', 'right', 'line')
    def __init__(self, left, op, right, line=0):
        self.left = left; self.op = op; self.right = right; self.line = line

class UnaryOpNode(Node):
    __slots__ = ('op', 'operand', 'line')
    def __init__(self, op, operand, line=0):
        self.op = op; self.operand = operand; self.line = line

class AssignNode(Node):
    __slots__ = ('targets', 'values', 'local', 'type_anns', 'line')
    def __init__(self, targets, values, local=False, type_anns=None, line=0):
        self.targets = targets   # list of lvalue nodes
        self.values = values     # list of expr nodes
        self.local = local
        self.type_anns = type_anns or []
        self.line = line

class AugAssignNode(Node):
    __slots__ = ('target', 'op', 'value', 'line')
    def __init__(self, target, op, value, line=0):
        self.target = target; self.op = op; self.value = value; self.line = line

class PrintNode(Node):
    __slots__ = ('args', 'line')
    def __init__(self, args, line=0): self.args = args; self.line = line

class IfNode(Node):
    __slots__ = ('condition', 'body', 'elseifs', 'else_body', 'line')
    def __init__(self, condition, body, elseifs, else_body, line=0):
        self.condition = condition; self.body = body
        self.elseifs = elseifs; self.else_body = else_body; self.line = line

class WhileNode(Node):
    __slots__ = ('condition', 'body', 'line')
    def __init__(self, condition, body, line=0):
        self.condition = condition; self.body = body; self.line = line

class ForNumNode(Node):
    __slots__ = ('var', 'start', 'stop', 'step', 'body', 'line')
    def __init__(self, var, start, stop, step, body, line=0):
        self.var = var; self.start = start; self.stop = stop
        self.step = step; self.body = body; self.line = line

class ForInNode(Node):
    __slots__ = ('vars', 'iters', 'body', 'line')
    def __init__(self, vars_, iters, body, line=0):
        self.vars = vars_; self.iters = iters; self.body = body; self.line = line

class RepeatNode(Node):
    __slots__ = ('body', 'condition', 'line')
    def __init__(self, body, condition, line=0):
        self.body = body; self.condition = condition; self.line = line

class FunctionNode(Node):
    def __init__(self, name, params, body, return_type=None, variadic=False, line=0):
        self.name = name; self.params = params; self.body = body
        self.return_type = return_type; self.variadic = variadic; self.line = line
        self._local = False; self._path = None; self._base = None

class LambdaNode(Node):
    __slots__ = ('params', 'body', 'variadic', 'line')
    def __init__(self, params, body, variadic=False, line=0):
        self.params = params; self.body = body; self.variadic = variadic; self.line = line

class CallNode(Node):
    __slots__ = ('callee', 'args', 'line')
    def __init__(self, callee, args, line=0):
        self.callee = callee; self.args = args; self.line = line

class MethodCallNode(Node):
    __slots__ = ('obj', 'method', 'args', 'line')
    def __init__(self, obj, method, args, line=0):
        self.obj = obj; self.method = method; self.args = args; self.line = line

class ReturnNode(Node):
    __slots__ = ('values', 'line')
    def __init__(self, values, line=0): self.values = values; self.line = line

class BreakNode(Node):
    __slots__ = ('line',)
    def __init__(self, line=0): self.line = line

class ContinueNode(Node):
    __slots__ = ('line',)
    def __init__(self, line=0): self.line = line

class ConcatNode(Node):
    __slots__ = ('left', 'right', 'line')
    def __init__(self, left, right, line=0):
        self.left = left; self.right = right; self.line = line

class ListNode(Node):
    __slots__ = ('items', 'line')
    def __init__(self, items, line=0): self.items = items; self.line = line

class TableNode(Node):
    __slots__ = ('entries', 'line')
    def __init__(self, entries, line=0): self.entries = entries; self.line = line

class IndexNode(Node):
    __slots__ = ('left', 'index', 'line')
    def __init__(self, left, index, line=0):
        self.left = left; self.index = index; self.line = line

class SliceNode(Node):
    __slots__ = ('left', 'start', 'stop', 'step', 'line')
    def __init__(self, left, start, stop, step, line=0):
        self.left = left; self.start = start; self.stop = stop
        self.step = step; self.line = line

class MemberNode(Node):
    __slots__ = ('left', 'name', 'line')
    def __init__(self, left, name, line=0):
        self.left = left; self.name = name; self.line = line

class TernaryNode(Node):
    __slots__ = ('condition', 'true_val', 'false_val', 'line')
    def __init__(self, condition, true_val, false_val, line=0):
        self.condition = condition; self.true_val = true_val
        self.false_val = false_val; self.line = line

class NullCoalNode(Node):
    __slots__ = ('left', 'right', 'line')
    def __init__(self, left, right, line=0):
        self.left = left; self.right = right; self.line = line

class TryNode(Node):
    __slots__ = ('body', 'catch_var', 'catch_body', 'finally_body', 'line')
    def __init__(self, body, catch_var, catch_body, finally_body, line=0):
        self.body = body; self.catch_var = catch_var
        self.catch_body = catch_body; self.finally_body = finally_body; self.line = line

class ThrowNode(Node):
    __slots__ = ('value', 'line')
    def __init__(self, value, line=0): self.value = value; self.line = line

class ClassNode(Node):
    __slots__ = ('name', 'parent', 'body', 'line')
    def __init__(self, name, parent, body, line=0):
        self.name = name; self.parent = parent; self.body = body; self.line = line

class NewNode(Node):
    __slots__ = ('cls', 'args', 'line')
    def __init__(self, cls, args, line=0):
        self.cls = cls; self.args = args; self.line = line

class TypeofNode(Node):
    __slots__ = ('expr', 'line')
    def __init__(self, expr, line=0): self.expr = expr; self.line = line

class InstanceofNode(Node):
    __slots__ = ('expr', 'cls_name', 'line')
    def __init__(self, expr, cls_name, line=0):
        self.expr = expr; self.cls_name = cls_name; self.line = line

class LengthNode(Node):
    __slots__ = ('expr', 'line')
    def __init__(self, expr, line=0): self.expr = expr; self.line = line

class ImportNode(Node):
    __slots__ = ('path', 'names', 'alias', 'line')
    def __init__(self, path, names, alias, line=0):
        self.path = path; self.names = names; self.alias = alias; self.line = line

class ExportNode(Node):
    __slots__ = ('stmt', 'line')
    def __init__(self, stmt, line=0): self.stmt = stmt; self.line = line

class DecoratorNode(Node):
    __slots__ = ('decorators', 'stmt', 'line')
    def __init__(self, decorators, stmt, line=0):
        self.decorators = decorators; self.stmt = stmt; self.line = line

# ─────────────────────────────────────────────────────────────────────────────
# PARSER
# ─────────────────────────────────────────────────────────────────────────────

class ParseError(Exception):
    pass

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset=0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]  # EOF

    def consume(self, type_=None) -> Token:
        tok = self.tokens[self.pos]
        if type_ and tok.type != type_:
            raise ParseError(
                f"Line {tok.line}:{tok.col}: Expected {type_}, got {tok.type} ({tok.value!r})"
            )
        self.pos += 1
        return tok

    def match(self, *types) -> bool:
        return self.peek().type in types

    def try_consume(self, type_) -> Optional[Token]:
        if self.match(type_):
            return self.consume()
        return None

    def parse(self) -> List[Node]:
        stmts = []
        while not self.match('EOF'):
            s = self.statement()
            if isinstance(s, list):
                stmts.extend(s)
            elif s is not None:
                stmts.append(s)
        return stmts

    # ── Statements ──────────────────────────────────────────────────────────

    def statement(self) -> Any:
        self.try_consume('SEMICOLON')
        tok = self.peek()
        t = tok.type

        # Decorators
        if t == 'AT':
            return self.decorator_stmt()
        if t == 'LOCAL':
            return self.local_stmt()
        if t == 'EXPORT':
            return self.export_stmt()
        if t == 'IMPORT':
            return self.import_stmt()
        if t == 'FUNCTION':
            return self.function_def()
        if t == 'CLASS':
            return self.class_def()
        if t == 'IF':
            return self.if_stmt()
        if t == 'WHILE':
            return self.while_stmt()
        if t == 'FOR':
            return self.for_stmt()
        if t == 'REPEAT':
            return self.repeat_stmt()
        if t == 'RETURN':
            return self.return_stmt()
        if t == 'BREAK':
            self.consume('BREAK')
            return BreakNode(tok.line)
        if t == 'CONTINUE':
            self.consume('CONTINUE')
            return ContinueNode(tok.line)
        if t == 'PRINT':
            return self.print_stmt()
        if t == 'TRY':
            return self.try_stmt()
        if t == 'THROW':
            return self.throw_stmt()
        if t == 'DO':
            self.consume('DO')
            body = self.block(['END'])
            self.consume('END')
            return body  # bare do..end block
        # Expression statement (assignment, call, augmented assignment)
        return self.expr_stmt()

    def decorator_stmt(self):
        decorators = []
        line = self.peek().line
        while self.match('AT'):
            self.consume('AT')
            name = self.consume('NAME').value
            args = []
            if self.match('LPAREN'):
                args = self._call_args()
            decorators.append((name, args))
        stmt = self.statement()
        return DecoratorNode(decorators, stmt, line)

    def export_stmt(self):
        line = self.peek().line
        self.consume('EXPORT')
        stmt = self.statement()
        return ExportNode(stmt, line)

    def import_stmt(self):
        line = self.peek().line
        self.consume('IMPORT')
        # import "path"  or  import name from "path"
        names = []
        alias = None
        if self.match('STRING'):
            path = self.consume('STRING').value
        elif self.match('LBRACE'):
            self.consume('LBRACE')
            while not self.match('RBRACE'):
                names.append(self.consume('NAME').value)
                self.try_consume('COMMA')
            self.consume('RBRACE')
            self.consume('FROM')
            path = self.consume('STRING').value
        else:
            alias = self.consume('NAME').value
            self.consume('FROM')
            path = self.consume('STRING').value
        return ImportNode(path, names, alias, line)

    def local_stmt(self):
        line = self.peek().line
        self.consume('LOCAL')
        # local function ...
        if self.match('FUNCTION'):
            node = self.function_def(local=True)
            return node
        # local names [: types] = exprs
        names = [self.consume('NAME').value]
        type_anns = [None]
        if self.match('COLON'):
            self.consume('COLON')
            type_anns[-1] = self.consume('NAME').value
        while self.match('COMMA'):
            self.consume('COMMA')
            names.append(self.consume('NAME').value)
            if self.match('COLON'):
                self.consume('COLON')
                type_anns.append(self.consume('NAME').value)
            else:
                type_anns.append(None)
        if not self.match('ASSIGN'):
            # local x  (no initialiser) — default to nil
            return AssignNode(
                [NameNode(n, line) for n in names],
                [NilNode(line) for _ in names],
                local=True, type_anns=type_anns, line=line
            )
        self.consume('ASSIGN')
        values = self._expr_list()
        return AssignNode(
            [NameNode(n, line) for n in names],
            values, local=True, type_anns=type_anns, line=line
        )

    def function_def(self, local=False):
        line = self.peek().line
        self.consume('FUNCTION')
        # name may be dotted: a.b.c or a:b
        name_tok = self.consume('NAME')
        name = name_tok.value
        # support dotted / colon names -> build as member assignment later
        method_self = False
        extra_path = []
        while self.match('DOT'):
            self.consume('DOT')
            extra_path.append(self.consume('NAME').value)
        if self.match('COLON'):
            self.consume('COLON')
            extra_path.append(self.consume('NAME').value)
            method_self = True
        params, variadic = self._param_list()
        if method_self:
            params = [('self', None)] + params
        body = self.block(['END'])
        self.consume('END')
        return_type = None
        fn = FunctionNode(name, params, body, return_type=return_type,
                          variadic=variadic, line=line)
        if extra_path:
            # e.g. function Animal:speak() => assign to Animal.speak
            fn._path = extra_path
            fn._base = name
        fn._local = local
        return fn

    def _param_list(self):
        self.consume('LPAREN')
        params = []
        variadic = False
        while not self.match('RPAREN'):
            if self.match('DOTDOTDOT'):
                self.consume('DOTDOTDOT')
                variadic = True
                break
            if self.match('SELF'):
                pname = self.consume('SELF').value
            else:
                pname = self.consume('NAME').value
            ptype = None
            if self.match('COLON'):
                self.consume('COLON')
                ptype = self.consume('NAME').value
            params.append((pname, ptype))
            self.try_consume('COMMA')
        self.consume('RPAREN')
        return params, variadic

    def class_def(self):
        line = self.peek().line
        self.consume('CLASS')
        name = self.consume('NAME').value
        parent = None
        if self.match('EXTENDS'):
            self.consume('EXTENDS')
            parent = self.consume('NAME').value
        body = self.block(['END'])
        self.consume('END')
        return ClassNode(name, parent, body, line)

    def if_stmt(self):
        line = self.peek().line
        self.consume('IF')
        condition = self.expr()
        self.consume('THEN')
        body = self.block(['ELSEIF', 'ELSE', 'END'])
        elseifs = []
        while self.match('ELSEIF'):
            self.consume('ELSEIF')
            ec = self.expr()
            self.consume('THEN')
            eb = self.block(['ELSEIF', 'ELSE', 'END'])
            elseifs.append((ec, eb))
        else_body = None
        if self.match('ELSE'):
            self.consume('ELSE')
            else_body = self.block(['END'])
        self.consume('END')
        return IfNode(condition, body, elseifs, else_body, line)

    def while_stmt(self):
        line = self.peek().line
        self.consume('WHILE')
        condition = self.expr()
        self.consume('DO')
        body = self.block(['END'])
        self.consume('END')
        return WhileNode(condition, body, line)

    def for_stmt(self):
        line = self.peek().line
        self.consume('FOR')
        var = self.consume('NAME').value
        # numeric for:  for i = start, stop [, step] do
        if self.match('ASSIGN'):
            self.consume('ASSIGN')
            start = self.expr()
            self.consume('COMMA')
            stop = self.expr()
            step = None
            if self.match('COMMA'):
                self.consume('COMMA')
                step = self.expr()
            self.consume('DO')
            body = self.block(['END'])
            self.consume('END')
            return ForNumNode(var, start, stop, step, body, line)
        # generic for:  for k, v in ... do
        vars_ = [var]
        while self.match('COMMA'):
            self.consume('COMMA')
            vars_.append(self.consume('NAME').value)
        self.consume('IN')
        iters = self._expr_list()
        self.consume('DO')
        body = self.block(['END'])
        self.consume('END')
        return ForInNode(vars_, iters, body, line)

    def repeat_stmt(self):
        line = self.peek().line
        self.consume('REPEAT')
        body = self.block(['UNTIL'])
        self.consume('UNTIL')
        condition = self.expr()
        return RepeatNode(body, condition, line)

    def return_stmt(self):
        line = self.peek().line
        self.consume('RETURN')
        # optional return values
        values = []
        stop_types = {'END', 'ELSE', 'ELSEIF', 'UNTIL', 'EOF', 'CATCH', 'FINALLY'}
        if not self.match(*stop_types):
            values = self._expr_list()
        return ReturnNode(values, line)

    def print_stmt(self):
        line = self.peek().line
        self.consume('PRINT')
        self.consume('LPAREN')
        args = []
        while not self.match('RPAREN'):
            args.append(self.expr())
            self.try_consume('COMMA')
        self.consume('RPAREN')
        return PrintNode(args, line)

    def try_stmt(self):
        line = self.peek().line
        self.consume('TRY')
        body = self.block(['CATCH', 'FINALLY', 'END'])
        catch_var = None
        catch_body = None
        if self.match('CATCH'):
            self.consume('CATCH')
            if self.match('NAME'):
                catch_var = self.consume('NAME').value
            catch_body = self.block(['FINALLY', 'END'])
        finally_body = None
        if self.match('FINALLY'):
            self.consume('FINALLY')
            finally_body = self.block(['END'])
        self.consume('END')
        return TryNode(body, catch_var, catch_body, finally_body, line)

    def throw_stmt(self):
        line = self.peek().line
        self.consume('THROW')
        value = self.expr()
        return ThrowNode(value, line)

    def expr_stmt(self):
        """Assignment, augmented assignment, or expression (call)."""
        line = self.peek().line
        lhs = self._lvalue_or_expr()

        # Augmented assignment
        aug_map = {
            'PLUS_EQ': '+', 'MINUS_EQ': '-', 'STAR_EQ': '*', 'SLASH_EQ': '/',
            'PERCENT_EQ': '%', 'DSTAR_EQ': '**', 'DSLASH_EQ': '//',
        }
        if self.peek().type in aug_map:
            op = aug_map[self.consume().type]
            value = self.expr()
            return AugAssignNode(lhs, op, value, line)

        # Multiple lvalues:  a, b = 1, 2
        if self.match('COMMA'):
            targets = [lhs]
            while self.match('COMMA'):
                self.consume('COMMA')
                targets.append(self._lvalue_or_expr())
            self.consume('ASSIGN')
            values = self._expr_list()
            return AssignNode(targets, values, local=False, line=line)

        # Simple assign
        if self.match('ASSIGN'):
            self.consume('ASSIGN')
            values = self._expr_list()
            return AssignNode([lhs], values, local=False, line=line)

        # Just an expression statement (function call, etc.)
        return lhs

    def _lvalue_or_expr(self):
        """Parse a primary expression that can serve as an lvalue."""
        return self.expr()

    def block(self, stop_tokens) -> List[Node]:
        stmts = []
        stop = set(stop_tokens) | {'EOF'}
        while self.peek().type not in stop:
            self.try_consume('SEMICOLON')
            if self.peek().type in stop:
                break
            s = self.statement()
            if isinstance(s, list):
                stmts.extend(s)
            elif s is not None:
                stmts.append(s)
        return stmts

    def _expr_list(self) -> List[Node]:
        exprs = [self.expr()]
        while self.match('COMMA'):
            self.consume('COMMA')
            exprs.append(self.expr())
        return exprs

    def _call_args(self) -> List[Node]:
        self.consume('LPAREN')
        args = []
        while not self.match('RPAREN'):
            if self.match('DOTDOTDOT'):
                self.consume('DOTDOTDOT')
                args.append(VarArgNode())
            else:
                args.append(self.expr())
            self.try_consume('COMMA')
        self.consume('RPAREN')
        return args

    # ── Expression parsing (precedence climbing) ────────────────────────────

    def expr(self):
        return self._ternary()

    def _ternary(self):
        """value if cond else other   OR   null-coalescing  a ?? b"""
        node = self._null_coal()
        # Only treat 'if' as ternary when it is on the SAME line as the
        # preceding expression — otherwise it starts a new if-statement.
        if self.match('IF') and self.peek().line == getattr(node, 'line', -1):
            line = self.peek().line
            self.consume('IF')
            cond = self._null_coal()
            self.consume('ELSE')
            false_val = self._ternary()
            return TernaryNode(cond, node, false_val, line)
        return node

    def _null_coal(self):
        left = self._or_expr()
        while self.match('NULLCOAL'):
            line = self.peek().line
            self.consume('NULLCOAL')
            right = self._or_expr()
            left = NullCoalNode(left, right, line)
        return left

    def _or_expr(self):
        left = self._and_expr()
        while self.match('OR'):
            line = self.peek().line
            op = self.consume().value
            right = self._and_expr()
            left = BinOpNode(left, op, right, line)
        return left

    def _and_expr(self):
        left = self._not_expr()
        while self.match('AND'):
            line = self.peek().line
            op = self.consume().value
            right = self._not_expr()
            left = BinOpNode(left, op, right, line)
        return left

    def _not_expr(self):
        if self.match('NOT'):
            line = self.peek().line
            self.consume()
            return UnaryOpNode('not', self._not_expr(), line)
        return self._compare()

    def _compare(self):
        left = self._bitor()
        while self.match('EQ', 'NEQ', 'LT', 'GT', 'LTE', 'GTE', 'INSTANCEOF'):
            line = self.peek().line
            op = self.consume()
            if op.type == 'INSTANCEOF':
                cls_name = self.consume('NAME').value
                left = InstanceofNode(left, cls_name, line)
            else:
                right = self._bitor()
                left = BinOpNode(left, op.value, right, line)
        return left

    def _bitor(self):
        left = self._bitxor()
        while self.match('PIPE'):
            line = self.peek().line
            self.consume()
            right = self._bitxor()
            left = BinOpNode(left, '|', right, line)
        return left

    def _bitxor(self):
        left = self._bitand()
        while self.match('CARET'):
            line = self.peek().line
            self.consume()
            right = self._bitand()
            left = BinOpNode(left, '^', right, line)
        return left

    def _bitand(self):
        left = self._bitshift()
        while self.match('AMP'):
            line = self.peek().line
            self.consume()
            right = self._bitshift()
            left = BinOpNode(left, '&', right, line)
        return left

    def _bitshift(self):
        left = self._concat()
        while self.match('LSHIFT', 'RSHIFT'):
            line = self.peek().line
            op = self.consume().value
            right = self._concat()
            left = BinOpNode(left, op, right, line)
        return left

    def _concat(self):
        left = self._add()
        if self.match('DOTDOT'):
            line = self.peek().line
            self.consume('DOTDOT')
            right = self._concat()
            return ConcatNode(left, right, line)
        return left

    def _add(self):
        left = self._mul()
        while self.match('PLUS', 'MINUS'):
            line = self.peek().line
            op = self.consume().value
            right = self._mul()
            left = BinOpNode(left, op, right, line)
        return left

    def _mul(self):
        left = self._power()
        while self.match('STAR', 'SLASH', 'PERCENT', 'DSLASH'):
            line = self.peek().line
            op = self.consume().value
            right = self._power()
            left = BinOpNode(left, op, right, line)
        return left

    def _power(self):
        left = self._unary()
        if self.match('DSTAR'):
            line = self.peek().line
            self.consume('DSTAR')
            right = self._power()  # right-associative
            return BinOpNode(left, '**', right, line)
        return left

    def _unary(self):
        line = self.peek().line
        if self.match('MINUS'):
            self.consume()
            return UnaryOpNode('-', self._unary(), line)
        if self.match('TILDE'):
            self.consume()
            return UnaryOpNode('~', self._unary(), line)
        if self.match('HASH'):
            self.consume()
            return LengthNode(self._postfix(), line)
        if self.match('TYPEOF'):
            self.consume()
            return TypeofNode(self._postfix(), line)
        return self._postfix()

    def _postfix(self):
        node = self._primary()
        while True:
            if self.match('LPAREN'):
                line = self.peek().line
                args = self._call_args()
                node = CallNode(node, args, line)
            elif self.match('COLON') and self.peek(1).type == 'NAME' and self.peek(2).type == 'LPAREN':
                line = self.peek().line
                self.consume('COLON')
                method = self.consume('NAME').value
                args = self._call_args()
                node = MethodCallNode(node, method, args, line)
            elif self.match('DOT'):
                line = self.peek().line
                self.consume('DOT')
                member = self.consume('NAME').value
                node = MemberNode(node, member, line)
            elif self.match('LBRACKET'):
                line = self.peek().line
                self.consume('LBRACKET')
                # slice or index: [start:stop:step] or [idx]
                start = None
                stop = None
                step = None
                if not self.match('COLON'):
                    start = self.expr()
                if self.match('COLON'):
                    # slice
                    self.consume('COLON')
                    if not self.match('RBRACKET', 'COLON'):
                        stop = self.expr()
                    if self.match('COLON'):
                        self.consume('COLON')
                        if not self.match('RBRACKET'):
                            step = self.expr()
                    self.consume('RBRACKET')
                    node = SliceNode(node, start, stop, step, line)
                else:
                    self.consume('RBRACKET')
                    node = IndexNode(node, start, line)
            else:
                break
        return node

    def _primary(self):
        tok = self.peek()
        t = tok.type

        if t == 'NUMBER':
            self.consume()
            return NumberNode(tok.value, tok.line)
        if t == 'STRING':
            self.consume()
            return StringNode(tok.value, tok.line)
        if t == 'BOOL':
            self.consume()
            return BoolNode(tok.value, tok.line)
        if t == 'NIL':
            self.consume()
            return NilNode(tok.line)
        if t == 'DOTDOTDOT':
            self.consume()
            return VarArgNode(tok.line)
        if t == 'SELF':
            self.consume()
            return NameNode('self', tok.line)
        if t == 'SUPER':
            self.consume()
            return NameNode('__super__', tok.line)
        if t == 'NAME':
            self.consume()
            return NameNode(tok.value, tok.line)
        if t == 'FUNCTION':
            return self._lambda()
        if t == 'NEW':
            return self._new_expr()
        if t == 'LBRACKET':
            return self._list_literal()
        if t == 'LBRACE':
            return self._table_literal()
        if t == 'LPAREN':
            self.consume('LPAREN')
            node = self.expr()
            self.consume('RPAREN')
            return node
        raise ParseError(f"Line {tok.line}:{tok.col}: Unexpected token {tok.type} ({tok.value!r})")

    def _lambda(self):
        line = self.peek().line
        self.consume('FUNCTION')
        params, variadic = self._param_list()
        body = self.block(['END'])
        self.consume('END')
        return LambdaNode(params, body, variadic, line)

    def _new_expr(self):
        line = self.peek().line
        self.consume('NEW')
        cls = self.consume('NAME').value
        args = self._call_args() if self.match('LPAREN') else []
        return NewNode(cls, args, line)

    def _list_literal(self):
        line = self.peek().line
        self.consume('LBRACKET')
        items = []
        while not self.match('RBRACKET'):
            items.append(self.expr())
            self.try_consume('COMMA')
        self.consume('RBRACKET')
        return ListNode(items, line)

    def _table_literal(self):
        line = self.peek().line
        self.consume('LBRACE')
        entries = []
        while not self.match('RBRACE'):
            # [expr] = val  or  name = val  or  val
            if self.match('LBRACKET'):
                self.consume('LBRACKET')
                key = self.expr()
                self.consume('RBRACKET')
                self.consume('ASSIGN')
                val = self.expr()
                entries.append((key, val))
            elif self.match('NAME') and self.peek(1).type == 'ASSIGN':
                key = StringNode(self.consume('NAME').value)
                self.consume('ASSIGN')
                val = self.expr()
                entries.append((key, val))
            else:
                val = self.expr()
                entries.append((None, val))
            self.try_consume('COMMA')
            self.try_consume('SEMICOLON')
        self.consume('RBRACE')
        return TableNode(entries, line)


# ─────────────────────────────────────────────────────────────────────────────
# RUNTIME OBJECTS
# ─────────────────────────────────────────────────────────────────────────────

class LepError(Exception):
    """Runtime error thrown by `throw` statement."""
    def __init__(self, value):
        self.value = value
        super().__init__(str(value))

class BreakSignal(Exception): pass
class ContinueSignal(Exception): pass
class ReturnSignal(Exception):
    def __init__(self, values): self.values = values

class LepFunction:
    """A Leper language function (closure)."""
    def __init__(self, params, body, closure, variadic=False, name='<anonymous>'):
        self.params = params
        self.body = body
        self.closure = closure
        self.variadic = variadic
        self.name = name
    def __repr__(self):
        return f'<function {self.name}>'

class LepClass:
    """A Leper class definition."""
    def __init__(self, name, parent_cls, methods, fields):
        self.name = name
        self.parent_cls = parent_cls
        self.methods = methods   # dict name -> LepFunction
        self.fields = fields     # dict name -> default value
    def __repr__(self):
        return f'<class {self.name}>'

class LepInstance:
    """A Leper class instance."""
    def __init__(self, cls: LepClass):
        self.__lep_class__ = cls
        self.__dict__['_fields'] = {}
        # Copy parent fields first
        def inherit_fields(c):
            if c.parent_cls:
                inherit_fields(c.parent_cls)
            for k, v in c.fields.items():
                self._fields[k] = copy.deepcopy(v) if isinstance(v, (dict, list)) else v
        inherit_fields(cls)
    def get_method(self, name):
        cls = self.__lep_class__
        while cls:
            if name in cls.methods:
                return cls.methods[name]
            cls = cls.parent_cls
        return None
    def __repr__(self):
        return f'<{self.__lep_class__.name} instance>'

class LepCoroutine:
    """A Leper coroutine."""
    def __init__(self, fn: LepFunction, interp):
        self.fn = fn
        self.interp = interp
        self.status = 'suspended'
        self._thread = None
        self._send_val = None
        self._yield_val = None
        self._done = threading.Event()
        self._resume = threading.Event()
        self._result = None
        self._error = None

    def _run(self):
        try:
            env = Environment(self.fn.closure)
            for (pname, _), arg in zip(self.fn.params, self._initial_args):
                env.set(pname, arg, local=True)
            self.interp._coro_stack.append(self)
            try:
                self.interp.run(self.fn.body, env)
            except ReturnSignal as r:
                self._result = r.values[0] if r.values else None
            self.interp._coro_stack.pop()
        except Exception as e:
            self._error = e
        finally:
            self.status = 'dead'
            self._done.set()

    def resume(self, args):
        if self.status == 'dead':
            raise LepError('cannot resume dead coroutine')
        if self.status == 'running':
            raise LepError('cannot resume running coroutine')
        if self.status == 'suspended' and self._thread is None:
            self._initial_args = args
            self._thread = threading.Thread(target=self._run, daemon=True)
            self.status = 'running'
            self._thread.start()
        else:
            self._send_val = args[0] if args else None
            self.status = 'running'
            self._resume.set()
        self._done.wait()
        self._done.clear()
        if self._error:
            raise self._error
        return self._yield_val

    def yield_val(self, val):
        self._yield_val = val
        self._done.set()
        self._resume.wait()
        self._resume.clear()
        return self._send_val


class Environment:
    """Scoped variable environment."""
    __slots__ = ('vars', 'parent')
    def __init__(self, parent=None):
        self.vars: dict = {}
        self.parent: Optional['Environment'] = parent

    def get(self, name: str) -> Any:
        env = self
        while env is not None:
            if name in env.vars:
                return env.vars[name]
            env = env.parent
        raise NameError(f"Variable '{name}' is not defined")

    def try_get(self, name: str) -> Tuple[bool, Any]:
        env = self
        while env is not None:
            if name in env.vars:
                return True, env.vars[name]
            env = env.parent
        return False, None

    def set(self, name: str, value: Any, local: bool = False) -> None:
        if local:
            self.vars[name] = value
            return
        env = self
        while env is not None:
            if name in env.vars:
                env.vars[name] = value
                return
            env = env.parent
        # Create in current scope if not found
        self.vars[name] = value

    def set_local(self, name: str, value: Any) -> None:
        self.vars[name] = value

    def all_vars(self) -> dict:
        """Flatten all variables visible from this scope."""
        if self.parent:
            d = self.parent.all_vars()
        else:
            d = {}
        d.update(self.vars)
        return d


# ─────────────────────────────────────────────────────────────────────────────
# INTERPRETER
# ─────────────────────────────────────────────────────────────────────────────

class Interpreter:
    def __init__(self):
        self.global_env = Environment()
        self.cwd = os.getcwd()
        self._modules: dict = {}
        self._coro_stack: list = []
        self._exports: dict = {}
        self._setup_builtins()

    # ── Builtins ─────────────────────────────────────────────────────────────

    def _setup_builtins(self):
        g = self.global_env.vars

        # Core
        g['print']     = lambda args, env=None: print(*[self._display(a) for a in args])
        g['tostring']  = lambda args, env=None: self._display(args[0]) if args else 'null'
        g['tonumber']  = lambda args, env=None: self._to_number(args[0] if args else None)
        g['tobool']    = lambda args, env=None: bool(args[0]) if args else False
        g['type']      = lambda args, env=None: self._type_name(args[0] if args else None)
        g['typeof']    = g['type']
        g['assert']    = self._builtin_assert
        def _lep_error(args, env=None):
            raise LepError(args[0] if args else None)
        g['error']     = _lep_error
        g['pcall']     = self._builtin_pcall
        g['xpcall']    = self._builtin_xpcall
        g['select']    = self._builtin_select
        g['unpack']    = lambda args, env=None: args[0] if isinstance(args[0], list) else list(args[0].values())
        g['rawget']    = lambda args, env=None: (args[0] or {}).get(args[1]) if len(args) >= 2 else None
        g['rawset']    = lambda args, env=None: self._rawset(args)
        g['rawequal']  = lambda args, env=None: args[0] is args[1] if len(args) >= 2 else False
        g['pairs']     = self._builtin_pairs
        g['ipairs']    = self._builtin_ipairs
        g['next']      = self._builtin_next
        g['range']     = self._builtin_range
        g['require']   = self._builtin_require
        g['eval']      = self._builtin_eval
        g['spawn']     = self._builtin_spawn
        g['sleep']     = lambda args, env=None: time.sleep(float(args[0]) if args else 0)
        g['repr']      = lambda args, env=None: self._repr(args[0] if args else None)
        g['copy']      = lambda args, env=None: copy.copy(args[0]) if args else None
        g['deepcopy']  = lambda args, env=None: copy.deepcopy(args[0]) if args else None
        g['_G']        = g  # global table reference

        # Input / Output
        g['input']     = lambda args, env=None: input(self._display(args[0]) if args else '')
        g['read']      = self._builtin_read
        g['write']     = lambda args, env=None: print(*[self._display(a) for a in args], end='')
        g['writeln']   = lambda args, env=None: print(*[self._display(a) for a in args])

        # Math library
        _math = {
            'pi': math.pi, 'e': math.e, 'huge': math.inf, 'nan': math.nan,
            'abs': lambda a, e=None: abs(a[0]),
            'ceil': lambda a, e=None: math.ceil(a[0]),
            'floor': lambda a, e=None: math.floor(a[0]),
            'round': lambda a, e=None: round(a[0], int(a[1]) if len(a) > 1 else 0),
            'sqrt': lambda a, e=None: math.sqrt(a[0]),
            'pow': lambda a, e=None: a[0] ** a[1],
            'exp': lambda a, e=None: math.exp(a[0]),
            'log': lambda a, e=None: math.log(a[0], a[1] if len(a) > 1 else math.e),
            'log10': lambda a, e=None: math.log10(a[0]),
            'sin': lambda a, e=None: math.sin(a[0]),
            'cos': lambda a, e=None: math.cos(a[0]),
            'tan': lambda a, e=None: math.tan(a[0]),
            'asin': lambda a, e=None: math.asin(a[0]),
            'acos': lambda a, e=None: math.acos(a[0]),
            'atan': lambda a, e=None: math.atan2(a[0], a[1]) if len(a) > 1 else math.atan(a[0]),
            'min': lambda a, e=None: min(a),
            'max': lambda a, e=None: max(a),
            'clamp': lambda a, e=None: max(a[1], min(a[2], a[0])),
            'sign': lambda a, e=None: (1 if a[0] > 0 else -1 if a[0] < 0 else 0),
            'fmod': lambda a, e=None: math.fmod(a[0], a[1]),
            'modf': lambda a, e=None: list(math.modf(a[0])),
            'radians': lambda a, e=None: math.radians(a[0]),
            'degrees': lambda a, e=None: math.degrees(a[0]),
            'hypot': lambda a, e=None: math.hypot(*a),
            'gcd': lambda a, e=None: math.gcd(int(a[0]), int(a[1])),
            'lcm': lambda a, e=None: abs(int(a[0]) * int(a[1])) // math.gcd(int(a[0]), int(a[1])),
            'isnan': lambda a, e=None: math.isnan(a[0]),
            'isinf': lambda a, e=None: math.isinf(a[0]),
            'isint': lambda a, e=None: isinstance(a[0], int) or (isinstance(a[0], float) and a[0].is_integer()),
            'factorial': lambda a, e=None: math.factorial(int(a[0])),
        }
        g['math'] = _math

        # String library
        def _str_lib():
            def _format(args, env=None):
                fmt = args[0]
                rest = args[1:]
                # Simple Lua-style format
                result = fmt
                for val in rest:
                    for spec in ['%d', '%i', '%f', '%s', '%q', '%x', '%X', '%o']:
                        if spec in result:
                            if spec in ('%d', '%i'):
                                result = result.replace(spec, str(int(val)), 1)
                            elif spec == '%f':
                                result = result.replace(spec, str(float(val)), 1)
                            elif spec == '%s':
                                result = result.replace(spec, self._display(val), 1)
                            elif spec == '%q':
                                result = result.replace(spec, repr(str(val)), 1)
                            elif spec == '%x':
                                result = result.replace(spec, hex(int(val))[2:], 1)
                            elif spec == '%X':
                                result = result.replace(spec, hex(int(val))[2:].upper(), 1)
                            elif spec == '%o':
                                result = result.replace(spec, oct(int(val))[2:], 1)
                            break
                return result
            return {
                'len': lambda a, e=None: len(str(a[0])),
                'upper': lambda a, e=None: str(a[0]).upper(),
                'lower': lambda a, e=None: str(a[0]).lower(),
                'sub': lambda a, e=None: str(a[0])[int(a[1])-1:int(a[2]) if len(a)>2 else None],
                'rep': lambda a, e=None: str(a[0]) * int(a[1]),
                'reverse': lambda a, e=None: str(a[0])[::-1],
                'byte': lambda a, e=None: ord(str(a[0])[int(a[1])-1 if len(a)>1 else 0]),
                'char': lambda a, e=None: ''.join(chr(int(x)) for x in a),
                'find': lambda a, e=None: (str(a[0]).find(str(a[1])) + 1) if str(a[0]).find(str(a[1])) >= 0 else None,
                'match': lambda a, e=None: re.search(str(a[1]), str(a[0])),
                'gmatch': lambda a, e=None: re.findall(str(a[1]), str(a[0])),
                'gsub': lambda a, e=None: re.sub(str(a[1]), str(a[2]), str(a[0]), count=int(a[3]) if len(a)>3 else 0),
                'format': _format,
                'split': lambda a, e=None: str(a[0]).split(str(a[1]) if len(a)>1 else None),
                'trim': lambda a, e=None: str(a[0]).strip(),
                'ltrim': lambda a, e=None: str(a[0]).lstrip(),
                'rtrim': lambda a, e=None: str(a[0]).rstrip(),
                'startswith': lambda a, e=None: str(a[0]).startswith(str(a[1])),
                'endswith': lambda a, e=None: str(a[0]).endswith(str(a[1])),
                'replace': lambda a, e=None: str(a[0]).replace(str(a[1]), str(a[2])),
                'contains': lambda a, e=None: str(a[1]) in str(a[0]),
                'count': lambda a, e=None: str(a[0]).count(str(a[1])),
                'join': lambda a, e=None: str(a[0]).join([self._display(x) for x in a[1]]),
                'pad_left': lambda a, e=None: str(a[0]).rjust(int(a[1]), str(a[2]) if len(a)>2 else ' '),
                'pad_right': lambda a, e=None: str(a[0]).ljust(int(a[1]), str(a[2]) if len(a)>2 else ' '),
                'pad_center': lambda a, e=None: str(a[0]).center(int(a[1]), str(a[2]) if len(a)>2 else ' '),
            }
        g['string'] = _str_lib()

        # Table library
        def _insert(args, env=None):
            tbl = args[0]
            if isinstance(tbl, list):
                if len(args) == 2:
                    tbl.append(args[1])
                else:
                    tbl.insert(int(args[1])-1, args[2])
            elif isinstance(tbl, dict):
                key = len(tbl) + 1
                tbl[key] = args[1]
        def _remove(args, env=None):
            tbl = args[0]
            if isinstance(tbl, list):
                idx = int(args[1]) - 1 if len(args) > 1 else -1
                return tbl.pop(idx)
            elif isinstance(tbl, dict):
                key = args[1] if len(args) > 1 else max(tbl.keys())
                return tbl.pop(key, None)
        def _sort(args, env=None):
            tbl = args[0]
            comp = args[1] if len(args) > 1 else None
            if isinstance(tbl, list):
                if comp and isinstance(comp, LepFunction):
                    import functools
                    def cmp(a, b):
                        r = self._call_function(comp, [a, b], None)
                        return -1 if self.truthy(r) else 1
                    tbl.sort(key=functools.cmp_to_key(cmp))
                else:
                    tbl.sort()
        def _tbl_map(args, env=None):
            tbl, fn = args[0], args[1]
            items = tbl if isinstance(tbl, list) else list(tbl.values())
            return [self._call_function(fn, [v], None) for v in items]
        def _tbl_filter(args, env=None):
            tbl, fn = args[0], args[1]
            items = tbl if isinstance(tbl, list) else list(tbl.values())
            return [v for v in items if self.truthy(self._call_function(fn, [v], None))]
        def _tbl_reduce(args, env=None):
            tbl, fn = args[0], args[1]
            init = args[2] if len(args) > 2 else None
            items = tbl if isinstance(tbl, list) else list(tbl.values())
            acc = init if init is not None else items[0]
            start = 0 if init is not None else 1
            for v in items[start:]:
                acc = self._call_function(fn, [acc, v], None)
            return acc
        g['table'] = {
            'insert': _insert,
            'remove': _remove,
            'sort': _sort,
            'concat': lambda a, e=None: (a[1] if len(a)>1 else ',').join(self._display(x) for x in (a[0] if isinstance(a[0],list) else a[0].values())),
            'len': lambda a, e=None: len(a[0]),
            'keys': lambda a, e=None: list(a[0].keys()) if isinstance(a[0], dict) else list(range(1, len(a[0])+1)),
            'values': lambda a, e=None: list(a[0].values()) if isinstance(a[0], dict) else list(a[0]),
            'copy': lambda a, e=None: copy.copy(a[0]),
            'deepcopy': lambda a, e=None: copy.deepcopy(a[0]),
            'merge': lambda a, e=None: {**a[0], **a[1]} if len(a)>1 else dict(a[0]),
            'contains': lambda a, e=None: a[1] in (a[0] if isinstance(a[0], list) else a[0].values()),
            'indexOf': lambda a, e=None: (a[0].index(a[1]) + 1) if isinstance(a[0], list) and a[1] in a[0] else None,
            'reverse': lambda a, e=None: list(reversed(a[0])) if isinstance(a[0], list) else None,
            'flatten': lambda a, e=None: self._flatten(a[0]),
            'zip': lambda a, e=None: [list(x) for x in zip(*[x if isinstance(x, list) else list(x.values()) for x in a])],
            'map': _tbl_map,
            'filter': _tbl_filter,
            'reduce': _tbl_reduce,
            'any': lambda a, e=None: any(self.truthy(self._call_function(a[1],[v],None)) for v in (a[0] if isinstance(a[0],list) else a[0].values())),
            'all': lambda a, e=None: all(self.truthy(self._call_function(a[1],[v],None)) for v in (a[0] if isinstance(a[0],list) else a[0].values())),
        }

        # IO library
        g['io'] = {
            'read': lambda a, e=None: input(self._display(a[0]) if a else ''),
            'write': lambda a, e=None: print(*[self._display(x) for x in a], end=''),
            'writeln': lambda a, e=None: print(*[self._display(x) for x in a]),
            'open': lambda a, e=None: open(a[0], a[1] if len(a)>1 else 'r'),
            'close': lambda a, e=None: a[0].close(),
            'lines': lambda a, e=None: [line.rstrip('\n') for line in open(a[0])],
        }

        # VS tab editor — opens a real GUI window instead of rendering in-terminal
        def _open_vs_tab(args, env=None):
            path = args[0] if args else 'untitled.leper'
            import threading
            t = threading.Thread(target=_launch_vs_window, args=(path,), daemon=True)
            t.start()
            return None
        g['__open_vs_tab__'] = _open_vs_tab

        # OS library
        g['os'] = {
            'time': lambda a, e=None: time.time(),
            'clock': lambda a, e=None: time.process_time(),
            'date': lambda a, e=None: time.strftime(a[0] if a else '%c'),
            'exit': lambda a, e=None: sys.exit(int(a[0]) if a else 0),
            'getenv': lambda a, e=None: os.environ.get(a[0]) if a else None,
            'setenv': lambda a, e=None: os.environ.__setitem__(a[0], str(a[1])),
            'cwd': lambda a, e=None: os.getcwd(),
            'chdir': lambda a, e=None: os.chdir(a[0]) if a else None,
            'listdir': lambda a, e=None: os.listdir(a[0] if a else '.'),
            'exists': lambda a, e=None: os.path.exists(a[0]) if a else False,
            'mkdir': lambda a, e=None: os.makedirs(a[0], exist_ok=True) if a else None,
            'remove': lambda a, e=None: os.remove(a[0]) if a else None,
            'rename': lambda a, e=None: os.rename(a[0], a[1]) if len(a)>=2 else None,
            'sleep': lambda a, e=None: time.sleep(float(a[0])) if a else None,
        }

        # JSON library
        g['json'] = {
            'encode': lambda a, e=None: json.dumps(a[0], default=str),
            'decode': lambda a, e=None: json.loads(a[0]),
            'pretty': lambda a, e=None: json.dumps(a[0], indent=2, default=str),
        }

        # HTTP library (New)
        import requests
        def _http_get(args, env=None):
            resp = requests.get(args[0])
            # Return a Leper-friendly table (dictionary)
            return {
                'body': resp.text,
                'status': resp.status_code,
                'ok': resp.ok
            }
            
        g['http'] = {
            'get': _http_get
        }

        # Random library
        g['random'] = {
            'random': lambda a, e=None: random.random(),
            'int': lambda a, e=None: random.randint(int(a[0]), int(a[1])) if len(a)>=2 else random.randint(0,100),
            'float': lambda a, e=None: random.uniform(float(a[0]), float(a[1])) if len(a)>=2 else random.random(),
            'choice': lambda a, e=None: random.choice(a[0]) if a else None,
            'shuffle': lambda a, e=None: random.shuffle(a[0]) if a else None,
            'seed': lambda a, e=None: random.seed(a[0]) if a else random.seed(),
            'sample': lambda a, e=None: random.sample(a[0], int(a[1])) if len(a)>=2 else [],
        }

        # Coroutine library
        g['coroutine'] = {
            'create': lambda a, e=None: LepCoroutine(a[0], self) if a and isinstance(a[0], LepFunction) else None,
            'resume': lambda a, e=None: self._coro_resume(a),
            'yield': lambda a, e=None: self._coro_yield(a),
            'status': lambda a, e=None: a[0].status if a and isinstance(a[0], LepCoroutine) else 'dead',
            'wrap': lambda a, e=None: self._coro_wrap(a),
            'isyieldable': lambda a, e=None: bool(self._coro_stack),
            'running': lambda a, e=None: self._coro_stack[-1] if self._coro_stack else None,
        }


        # ── Browser stdlib ────────────────────────────────────────────────────
        # Exposed to Leper as the `browser` table.
        # The actual window/webview object is stored in g['_browser_state']
        # and populated by browser_host.py before running the .leper script.

        g['_browser_state'] = {
            'window': None,       # set by browser_host at runtime
            'tabs': [],
            'active': 0,
            'bookmarks': [],
            'history': [],
        }

        def _bsr(args, env=None):
            """Helper: get browser state dict."""
            return g['_browser_state']

        def _b_navigate(args, env=None):
            st = _bsr(args)
            url = str(args[0]) if args else 'about:blank'
            if not url.startswith('http'):
                url = 'https://' + url
            if st['window']:
                st['window'].load_url(url)
            if st['tabs'] and 0 <= st['active'] < len(st['tabs']):
                st['tabs'][st['active']]['url'] = url
            # add to history
            _b_history_push([url], env)
            return url

        def _b_back(args, env=None):
            st = _bsr(args)
            if st['window']:
                st['window'].evaluate_js('window.history.back()')

        def _b_forward(args, env=None):
            st = _bsr(args)
            if st['window']:
                st['window'].evaluate_js('window.history.forward()')

        def _b_reload(args, env=None):
            st = _bsr(args)
            if st['window']:
                st['window'].evaluate_js('window.location.reload()')

        def _b_get_url(args, env=None):
            st = _bsr(args)
            if st['window']:
                return st['window'].evaluate_js('window.location.href')
            return ''

        def _b_get_title(args, env=None):
            st = _bsr(args)
            if st['window']:
                return st['window'].evaluate_js('document.title')
            return ''

        def _b_eval_js(args, env=None):
            st = _bsr(args)
            js = str(args[0]) if args else ''
            if st['window']:
                return st['window'].evaluate_js(js)
            return None

        def _b_new_tab(args, env=None):
            st = _bsr(args)
            url = str(args[0]) if args else 'about:blank'
            if not url.startswith('http') and url != 'about:blank':
                url = 'https://' + url
            tab = {'url': url, 'title': 'New Tab', 'id': len(st['tabs'])}
            st['tabs'].append(tab)
            st['active'] = len(st['tabs']) - 1
            if st['window']:
                st['window'].load_url(url)
            return tab['id']

        def _b_close_tab(args, env=None):
            st = _bsr(args)
            idx = int(args[0]) if args else st['active']
            if 0 <= idx < len(st['tabs']):
                st['tabs'].pop(idx)
                st['active'] = max(0, min(st['active'], len(st['tabs']) - 1))
                if st['tabs'] and st['window']:
                    st['window'].load_url(st['tabs'][st['active']]['url'])

        def _b_switch_tab(args, env=None):
            st = _bsr(args)
            idx = int(args[0]) if args else 0
            if 0 <= idx < len(st['tabs']):
                st['active'] = idx
                if st['window']:
                    st['window'].load_url(st['tabs'][idx]['url'])

        def _b_get_tabs(args, env=None):
            return _bsr(args)['tabs']

        def _b_bookmark_add(args, env=None):
            st = _bsr(args)
            url   = str(args[0]) if args else _b_get_url([], env)
            title = str(args[1]) if len(args) > 1 else url
            bm = {'url': url, 'title': title}
            # avoid duplicates
            if not any(b['url'] == url for b in st['bookmarks']):
                st['bookmarks'].append(bm)
            return bm

        def _b_bookmark_remove(args, env=None):
            st = _bsr(args)
            url = str(args[0]) if args else ''
            st['bookmarks'] = [b for b in st['bookmarks'] if b['url'] != url]

        def _b_get_bookmarks(args, env=None):
            return _bsr(args)['bookmarks']

        def _b_history_push(args, env=None):
            st = _bsr(args)
            url = str(args[0]) if args else ''
            if url and url != 'about:blank':
                if not st['history'] or st['history'][-1] != url:
                    st['history'].append(url)
                    if len(st['history']) > 500:
                        st['history'] = st['history'][-500:]

        def _b_get_history(args, env=None):
            h = _bsr(args)['history']
            return list(reversed(h))

        def _b_clear_history(args, env=None):
            _bsr(args)['history'] = []

        def _b_save_state(args, env=None):
            import json as _json
            st = _bsr(args)
            path = str(args[0]) if args else 'browser_state.json'
            data = {
                'bookmarks': st['bookmarks'],
                'history':   st['history'],
                'tabs':      st['tabs'],
            }
            with open(path, 'w') as _f:
                _json.dump(data, _f, indent=2)

        def _b_load_state(args, env=None):
            import json as _json
            st = _bsr(args)
            path = str(args[0]) if args else 'browser_state.json'
            try:
                with open(path) as _f:
                    data = _json.load(_f)
                st['bookmarks'] = data.get('bookmarks', [])
                st['history']   = data.get('history', [])
                st['tabs']      = data.get('tabs', [])
            except FileNotFoundError:
                pass

        g['browser'] = {
            'navigate':         _b_navigate,
            'back':             _b_back,
            'forward':          _b_forward,
            'reload':           _b_reload,
            'get_url':          _b_get_url,
            'get_title':        _b_get_title,
            'eval_js':          _b_eval_js,
            'new_tab':          _b_new_tab,
            'close_tab':        _b_close_tab,
            'switch_tab':       _b_switch_tab,
            'get_tabs':         _b_get_tabs,
            'bookmark_add':     _b_bookmark_add,
            'bookmark_remove':  _b_bookmark_remove,
            'get_bookmarks':    _b_get_bookmarks,
            'get_history':      _b_get_history,
            'clear_history':    _b_clear_history,
            'save_state':       _b_save_state,
            'load_state':       _b_load_state,
        }

        # Filesystem (top-level convenience)
        g['read_file']  = lambda a, e=None: open(a[0]).read() if a else ''
        g['write_file'] = lambda a, e=None: self._write_file(a)
        g['mkdir']      = lambda a, e=None: os.makedirs(a[0], exist_ok=True) if a else None
        g['ls']         = lambda a, e=None: os.listdir(a[0] if a else '.')

    # ── Builtin helpers ──────────────────────────────────────────────────────

    def _builtin_assert(self, args, env=None):
        if not args or not self.truthy(args[0]):
            msg = args[1] if len(args) > 1 else 'assertion failed'
            raise LepError(msg)
        return args[0]

    def _builtin_pcall(self, args, env=None):
        if not args:
            return [False, 'pcall: no function']
        fn = args[0]
        fn_args = args[1:]
        try:
            result = self._call_function(fn, fn_args, None)
            return [True, result]
        except (LepError, Exception) as e:
            return [False, str(e)]

    def _builtin_xpcall(self, args, env=None):
        if len(args) < 2:
            return [False, 'xpcall: needs function and handler']
        fn, handler = args[0], args[1]
        fn_args = args[2:]
        try:
            result = self._call_function(fn, fn_args, None)
            return [True, result]
        except Exception as e:
            try:
                h_result = self._call_function(handler, [str(e)], None)
                return [False, h_result]
            except Exception:
                return [False, str(e)]

    def _builtin_select(self, args, env=None):
        if not args:
            return None
        idx = args[0]
        rest = args[1:]
        if idx == '#':
            return len(rest)
        return rest[int(idx) - 1] if 0 < int(idx) <= len(rest) else None

    def _builtin_pairs(self, args, env=None):
        """Returns an iterator function for tables/lists."""
        tbl = args[0] if args else {}
        if isinstance(tbl, list):
            items = list(enumerate(tbl, 1))
        elif isinstance(tbl, dict):
            items = list(tbl.items())
        else:
            items = []
        idx = [0]
        def _next(a, e=None):
            if idx[0] < len(items):
                k, v = items[idx[0]]
                idx[0] += 1
                return [k, v]
            return None
        return _next

    def _builtin_ipairs(self, args, env=None):
        lst = args[0] if args else []
        items = lst if isinstance(lst, list) else list(lst.values())
        idx = [0]
        def _next(a, e=None):
            if idx[0] < len(items):
                i = idx[0]
                idx[0] += 1
                return [i + 1, items[i]]
            return None
        return _next

    def _builtin_next(self, args, env=None):
        tbl = args[0] if args else {}
        key = args[1] if len(args) > 1 else None
        if isinstance(tbl, dict):
            keys = list(tbl.keys())
            if key is None:
                if keys:
                    k = keys[0]
                    return [k, tbl[k]]
                return None
            if key in tbl:
                idx = keys.index(key)
                if idx + 1 < len(keys):
                    k = keys[idx + 1]
                    return [k, tbl[k]]
            return None
        return None

    def _builtin_range(self, args, env=None):
        if len(args) == 1:
            start, stop, step = 1, int(args[0]), 1
        elif len(args) == 2:
            start, stop, step = int(args[0]), int(args[1]), 1
        else:
            start, stop, step = int(args[0]), int(args[1]), int(args[2])
        return list(range(start, stop + 1, step))

    def _builtin_require(self, args, env=None):
        if not args or not isinstance(args[0], str):
            raise LepError('require expects a string module path')
        name = args[0]
        candidates = []
        if os.path.isabs(name) or os.path.dirname(name):
            candidates.append(name)
        else:
            for ext in ['', '.lpr', '.leper']:
                candidates.append(os.path.join(self.cwd, name + ext))
        path = None
        for p in candidates:
            if os.path.exists(p):
                path = p; break
        if path is None:
            raise LepError(f"Module '{name}' not found")
        if path in self._modules:
            return self._modules[path]
        if os.path.isdir(path):
            for initn in ['__init__.lpr', '__init__.leper']:
                ip = os.path.join(path, initn)
                if os.path.exists(ip):
                    path = ip; break
        with open(path) as f:
            code = f.read()
        tokens = tokenize(code)
        parser = Parser(tokens)
        ast = parser.parse()
        mod_env = Environment(self.global_env)
        interp = Interpreter()
        interp.cwd = os.path.dirname(os.path.abspath(path))
        interp.global_env = mod_env
        interp._setup_builtins()
        interp.run(ast, mod_env)
        module_table = dict(mod_env.vars)
        if interp._exports:
            module_table = interp._exports
        self._modules[path] = module_table
        return module_table

    def _builtin_eval(self, args, env=None):
        if not args or not isinstance(args[0], str):
            raise LepError('eval expects a string')
        code = args[0]
        tokens = tokenize(code)
        parser = Parser(tokens)
        ast = parser.parse()
        if env is None:
            env = self.global_env
        result = None
        try:
            self.run(ast, env)
        except ReturnSignal as r:
            result = r.values[0] if r.values else None
        return result

    def _builtin_spawn(self, args, env=None):
        if not args:
            raise LepError('spawn expects a function')
        fn = args[0]
        fn_args = args[1:]
        def runner():
            try:
                self._call_function(fn, fn_args, None)
            except Exception:
                pass
        t = threading.Thread(target=runner, daemon=True)
        t.start()
        return None

    def _builtin_read(self, args, env=None):
        prompt = args[0] if args else ''
        multiline = bool(args[1]) if len(args) > 1 else False
        if multiline:
            lines = []
            while True:
                try:
                    ln = input()
                    if ln.strip() == '.end':
                        break
                    lines.append(ln)
                except (EOFError, KeyboardInterrupt):
                    break
            return '\n'.join(lines)
        try:
            return input(self._display(prompt))
        except (EOFError, KeyboardInterrupt):
            return None

    def _rawset(self, args):
        if len(args) >= 3:
            obj, key, val = args[0], args[1], args[2]
            if isinstance(obj, dict):
                obj[key] = val
            elif isinstance(obj, list) and isinstance(key, int):
                while len(obj) < key:
                    obj.append(None)
                obj[key - 1] = val
            elif isinstance(obj, LepInstance):
                obj._fields[key] = val
        return args[0] if args else None

    def _write_file(self, args):
        if len(args) < 2:
            raise LepError('write_file expects (path, content)')
        path, content = args[0], args[1]
        dirname = os.path.dirname(path)
        if dirname:
            os.makedirs(dirname, exist_ok=True)
        with open(path, 'w') as f:
            f.write(str(content))

    def _flatten(self, lst, depth=None):
        result = []
        for item in (lst if isinstance(lst, list) else list(lst.values())):
            if isinstance(item, list) and (depth is None or depth > 0):
                result.extend(self._flatten(item, None if depth is None else depth - 1))
            else:
                result.append(item)
        return result

    def _coro_resume(self, args):
        if not args or not isinstance(args[0], LepCoroutine):
            raise LepError('coroutine.resume: expected coroutine')
        coro = args[0]
        resume_args = args[1:]
        try:
            result = coro.resume(resume_args)
            return [True, result]
        except Exception as e:
            return [False, str(e)]

    def _coro_yield(self, args):
        if not self._coro_stack:
            raise LepError('cannot yield outside coroutine')
        coro = self._coro_stack[-1]
        val = args[0] if args else None
        return coro.yield_val(val)

    def _coro_wrap(self, args):
        if not args or not isinstance(args[0], LepFunction):
            raise LepError('coroutine.wrap: expected function')
        coro = LepCoroutine(args[0], self)
        def wrapped(a, e=None):
            result = coro.resume(a or [])
            if coro.status == 'dead' and coro._error:
                raise coro._error
            return coro._yield_val
        return wrapped

    # ── Execution ────────────────────────────────────────────────────────────

    def run(self, stmts: List[Node], env: Optional[Environment] = None) -> None:
        if env is None:
            env = self.global_env
        for stmt in stmts:
            self.exec(stmt, env)

    def exec(self, node: Node, env: Environment) -> None:
        if isinstance(node, list):
            for n in node:
                self.exec(n, env)
            return

        t = type(node)

        if t is AssignNode:
            values = [self.eval(v, env) for v in node.values]
            # Expand trailing multi-return list ONLY when we have more targets than values
            # (indicating a multi-return function call result needs spreading)
            expanded = []
            for i, v in enumerate(values):
                if (isinstance(v, list) and i == len(values) - 1
                        and len(node.targets) > len(values)):
                    expanded.extend(v)
                else:
                    expanded.append(v)
            for i, target in enumerate(node.targets):
                val = expanded[i] if i < len(expanded) else None
                self._assign_target(target, val, env, node.local)

        elif t is AugAssignNode:
            current = self.eval(node.target, env)
            rhs = self.eval(node.value, env)
            result = self._apply_binop(node.op, current, rhs, node.line)
            self._assign_target(node.target, result, env, local=False)

        elif t is PrintNode:
            parts = [self._display(self.eval(a, env)) for a in node.args]
            print(*parts)

        elif t is IfNode:
            if self.truthy(self.eval(node.condition, env)):
                self.run(node.body, Environment(env))
            else:
                done = False
                for ec, eb in node.elseifs:
                    if self.truthy(self.eval(ec, env)):
                        self.run(eb, Environment(env))
                        done = True
                        break
                if not done and node.else_body is not None:
                    self.run(node.else_body, Environment(env))

        elif t is WhileNode:
            while self.truthy(self.eval(node.condition, env)):
                loop_env = Environment(env)
                try:
                    self.run(node.body, loop_env)
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue

        elif t is ForNumNode:
            start = self.eval(node.start, env)
            stop  = self.eval(node.stop, env)
            step  = self.eval(node.step, env) if node.step else 1
            if step == 0:
                raise LepError(f"Line {node.line}: for step cannot be zero")
            i = start
            while (step > 0 and i <= stop) or (step < 0 and i >= stop):
                loop_env = Environment(env)
                loop_env.set_local(node.var, i)
                try:
                    self.run(node.body, loop_env)
                except BreakSignal:
                    break
                except ContinueSignal:
                    pass
                i += step

        elif t is ForInNode:
            iters = [self.eval(it, env) for it in node.iters]
            # iters[0] is the iterator function (or iterable)
            iter_fn = iters[0]
            state = iters[1] if len(iters) > 1 else None
            control = iters[2] if len(iters) > 2 else None

            # Handle Python iterables directly
            if isinstance(iter_fn, (list, dict)):
                iterable = iter_fn
                if isinstance(iterable, list):
                    items = [(i+1, v) for i, v in enumerate(iterable)]
                else:
                    items = list(iterable.items())
                for item in items:
                    loop_env = Environment(env)
                    vals = item if isinstance(item, tuple) else (item,)
                    for j, vname in enumerate(node.vars):
                        loop_env.set_local(vname, vals[j] if j < len(vals) else None)
                    try:
                        self.run(node.body, loop_env)
                    except BreakSignal:
                        break
                    except ContinueSignal:
                        continue
            else:
                # Iterator protocol: iter_fn(state, control) -> values
                while True:
                    if callable(iter_fn) or isinstance(iter_fn, LepFunction):
                        try:
                            result = self._call_function(iter_fn, [state, control] if state is not None else [], None)
                        except Exception:
                            break
                    else:
                        break

                    if result is None:
                        break
                    vals = result if isinstance(result, list) else [result]
                    if not vals or vals[0] is None:
                        break
                    control = vals[0]

                    loop_env = Environment(env)
                    for j, vname in enumerate(node.vars):
                        loop_env.set_local(vname, vals[j] if j < len(vals) else None)
                    try:
                        self.run(node.body, loop_env)
                    except BreakSignal:
                        break
                    except ContinueSignal:
                        continue

        elif t is RepeatNode:
            while True:
                loop_env = Environment(env)
                try:
                    self.run(node.body, loop_env)
                except BreakSignal:
                    break
                except ContinueSignal:
                    pass
                if self.truthy(self.eval(node.condition, loop_env)):
                    break

        elif t is FunctionNode:
            fn = LepFunction(node.params, node.body, env, node.variadic, node.name)
            if hasattr(node, '_path') and node._path:
                # dotted assignment: a.b = fn
                base_val = env.get(node._base)
                target = base_val
                for part in node._path[:-1]:
                    if isinstance(target, dict):
                        target = target[part]
                    elif isinstance(target, LepInstance):
                        target = target._fields[part]
                last = node._path[-1]
                if isinstance(target, dict):
                    target[last] = fn
                elif isinstance(target, LepInstance):
                    target._fields[last] = fn
                elif isinstance(target, LepClass):
                    target.methods[last] = fn
            else:
                env.set(node.name, fn, local=getattr(node, '_local', False))

        elif t is LambdaNode:
            return LepFunction(node.params, node.body, env, node.variadic)

        elif t is ClassNode:
            self._exec_class(node, env)

        elif t is ImportNode:
            self._exec_import(node, env)

        elif t is ExportNode:
            self.exec(node.stmt, env)
            # record exported names
            if isinstance(node.stmt, (AssignNode, FunctionNode, ClassNode)):
                name = node.stmt.targets[0].name if isinstance(node.stmt, AssignNode) else node.stmt.name
                self._exports[name] = env.get(name)

        elif t is DecoratorNode:
            # Execute the inner statement first
            self.exec(node.stmt, env)
            # Then apply decorators in reverse
            fn_name = node.stmt.name if hasattr(node.stmt, 'name') else None
            if fn_name:
                fn_val = env.get(fn_name)
                for dec_name, dec_args in reversed(node.decorators):
                    dec = env.get(dec_name)
                    dargs = [self.eval(a, env) for a in dec_args]
                    fn_val = self._call_function(dec, [fn_val] + dargs, env)
                env.set(fn_name, fn_val)

        elif t is TryNode:
            try:
                self.run(node.body, Environment(env))
            except (BreakSignal, ContinueSignal, ReturnSignal):
                raise  # control-flow signals must propagate
            except (LepError, Exception) as e:
                if node.catch_body is not None:
                    catch_env = Environment(env)
                    if node.catch_var:
                        err_val = e.value if isinstance(e, LepError) else str(e)
                        catch_env.set_local(node.catch_var, err_val)
                    try:
                        self.run(node.catch_body, catch_env)
                    except Exception:
                        raise
            finally:
                if node.finally_body:
                    self.run(node.finally_body, Environment(env))

        elif t is ThrowNode:
            val = self.eval(node.value, env)
            raise LepError(val)

        elif t is ReturnNode:
            values = [self.eval(v, env) for v in node.values]
            raise ReturnSignal(values)

        elif t is BreakNode:
            raise BreakSignal()

        elif t is ContinueNode:
            raise ContinueSignal()

        elif t in (CallNode, MethodCallNode):
            self.eval(node, env)

        elif isinstance(node, list):
            for n in node:
                self.exec(n, env)

        else:
            # Fallback: try to eval (e.g. bare expressions)
            try:
                self.eval(node, env)
            except Exception:
                raise RuntimeError(f"Unknown statement type: {type(node).__name__}")

    def _exec_class(self, node: ClassNode, env: Environment) -> None:
        parent_cls = None
        if node.parent:
            parent_cls = env.get(node.parent)
            if not isinstance(parent_cls, LepClass):
                raise LepError(f"'{node.parent}' is not a class")
        methods: dict = {}
        fields: dict = {}

        # A temporary env for running the class body
        cls_env = Environment(env)

        # Build a placeholder class so methods can reference it
        cls = LepClass(node.name, parent_cls, methods, fields)
        cls_env.set_local('self', None)  # placeholder

        for stmt in node.body:
            if isinstance(stmt, FunctionNode):
                fn = LepFunction(stmt.params, stmt.body, env, stmt.variadic, stmt.name)
                methods[stmt.name] = fn
            elif isinstance(stmt, AssignNode):
                # class-level field with default
                vals = [self.eval(v, env) for v in stmt.values]
                for target, val in zip(stmt.targets, vals):
                    if isinstance(target, NameNode):
                        fields[target.name] = val
            elif isinstance(stmt, list):
                for s in stmt:
                    self._exec_class_stmt(s, env, methods, fields)

        cls = LepClass(node.name, parent_cls, methods, fields)
        env.set(node.name, cls)

    def _exec_class_stmt(self, stmt, env, methods, fields):
        if isinstance(stmt, FunctionNode):
            fn = LepFunction(stmt.params, stmt.body, env, stmt.variadic, stmt.name)
            methods[stmt.name] = fn
        elif isinstance(stmt, AssignNode):
            vals = [self.eval(v, env) for v in stmt.values]
            for target, val in zip(stmt.targets, vals):
                if isinstance(target, NameNode):
                    fields[target.name] = val

    def _exec_import(self, node: ImportNode, env: Environment) -> None:
        module = self._builtin_require([node.path], env)
        if node.alias:
            env.set(node.alias, module, local=True)
        elif node.names:
            for name in node.names:
                val = module.get(name) if isinstance(module, dict) else None
                env.set(name, val, local=True)
        else:
            # import all
            if isinstance(module, dict):
                for k, v in module.items():
                    env.set(k, v, local=True)

    def _assign_target(self, target: Node, value: Any, env: Environment, local: bool) -> None:
        if isinstance(target, NameNode):
            env.set(target.name, value, local=local)
        elif isinstance(target, IndexNode):
            obj = self.eval(target.left, env)
            idx = self.eval(target.index, env)
            if isinstance(obj, list):
                idx = int(idx)
                while len(obj) < idx:
                    obj.append(None)
                obj[idx - 1] = value
            elif isinstance(obj, dict):
                obj[idx] = value
            elif isinstance(obj, LepInstance):
                obj._fields[idx] = value
        elif isinstance(target, MemberNode):
            obj = self.eval(target.left, env)
            if isinstance(obj, dict):
                obj[target.name] = value
            elif isinstance(obj, LepInstance):
                obj._fields[target.name] = value
            elif isinstance(obj, LepClass):
                obj.methods[target.name] = value
            else:
                raise LepError(f"Cannot set field '{target.name}' on {type(obj).__name__}")
        else:
            raise LepError(f"Invalid assignment target: {type(target).__name__}")

    # ── Evaluation ───────────────────────────────────────────────────────────

    def eval(self, node: Node, env: Environment) -> Any:
        t = type(node)

        if t is NumberNode: return node.value
        if t is StringNode: return node.value
        if t is BoolNode:   return node.value
        if t is NilNode:    return None
        if t is VarArgNode:
            ok, val = env.try_get('...')
            return val if ok else []

        if t is NameNode:
            return env.get(node.name)

        if t is LambdaNode:
            return LepFunction(node.params, node.body, env, node.variadic, '<lambda>')

        if t is ConcatNode:
            l = self._display(self.eval(node.left, env))
            r = self._display(self.eval(node.right, env))
            return l + r

        if t is BinOpNode:
            l = self.eval(node.left, env)
            r = self.eval(node.right, env)
            return self._apply_binop(node.op, l, r, node.line)

        if t is UnaryOpNode:
            val = self.eval(node.operand, env)
            op = node.op
            if op == '-':
                if isinstance(val, (int, float)): return -val
                raise LepError(f"Line {node.line}: cannot negate {self._type_name(val)}")
            if op == 'not': return not self.truthy(val)
            if op == '~':
                if isinstance(val, int): return ~val
                raise LepError(f"Line {node.line}: bitwise NOT requires integer")

        if t is LengthNode:
            val = self.eval(node.expr, env)
            if isinstance(val, (str, list)):
                return len(val)
            if isinstance(val, dict):
                return len(val)
            raise LepError(f"Line {node.line}: cannot get length of {self._type_name(val)}")

        if t is TypeofNode:
            val = self.eval(node.expr, env)
            return self._type_name(val)

        if t is InstanceofNode:
            val = self.eval(node.expr, env)
            if not isinstance(val, LepInstance):
                return False
            cls_ok, cls_val = env.try_get(node.cls_name)
            if not cls_ok or not isinstance(cls_val, LepClass):
                return False
            cls = val.__lep_class__
            while cls:
                if cls is cls_val:
                    return True
                cls = cls.parent_cls
            return False

        if t is TernaryNode:
            cond = self.eval(node.condition, env)
            return self.eval(node.true_val, env) if self.truthy(cond) else self.eval(node.false_val, env)

        if t is NullCoalNode:
            left = self.eval(node.left, env)
            return left if left is not None else self.eval(node.right, env)

        if t is ListNode:
            return [self.eval(item, env) for item in node.items]

        if t is TableNode:
            out = {}
            idx = 1
            for k, v in node.entries:
                if k is None:
                    out[idx] = self.eval(v, env)
                    idx += 1
                else:
                    out[self.eval(k, env)] = self.eval(v, env)
            return out

        if t is IndexNode:
            obj = self.eval(node.left, env)
            idx = self.eval(node.index, env)
            return self._index_get(obj, idx, node.line)

        if t is SliceNode:
            obj = self.eval(node.left, env)
            start = self.eval(node.start, env) if node.start is not None else None
            stop  = self.eval(node.stop, env)  if node.stop is not None else None
            step  = self.eval(node.step, env)  if node.step is not None else None
            return self._slice_get(obj, start, stop, step, node.line)

        if t is MemberNode:
            obj = self.eval(node.left, env)
            return self._member_get(obj, node.name, env, node.line)

        if t is CallNode:
            return self._eval_call(node, env)

        if t is MethodCallNode:
            return self._eval_method_call(node, env)

        if t is NewNode:
            cls_val = env.get(node.cls)
            if not isinstance(cls_val, LepClass):
                raise LepError(f"Line {node.line}: '{node.cls}' is not a class")
            args = [self.eval(a, env) for a in node.args]
            return self._instantiate(cls_val, args, env)

        raise RuntimeError(f"Unknown expression node: {type(node).__name__}")

    def _apply_binop(self, op: str, l: Any, r: Any, line: int = 0) -> Any:
        if op == '+':
            if isinstance(l, (int, float)) and isinstance(r, (int, float)):
                return l + r
            if isinstance(l, str) and isinstance(r, str):
                return l + r  # auto-concat for strings
            if isinstance(l, list) and isinstance(r, list):
                return l + r
            raise LepError(f"Line {line}: '+' not supported between {self._type_name(l)} and {self._type_name(r)}")
        if op == '-': return l - r
        if op == '*':
            if isinstance(l, (int, float)) and isinstance(r, (int, float)):
                return l * r
            if isinstance(l, str) and isinstance(r, int):
                return l * r
            return l * r
        if op == '/':
            if r == 0:
                raise LepError(f"Line {line}: division by zero")
            return l / r
        if op == '//':
            if r == 0:
                raise LepError(f"Line {line}: integer division by zero")
            return int(l // r)
        if op == '%':
            if r == 0:
                raise LepError(f"Line {line}: modulo by zero")
            return l % r
        if op == '**': return l ** r
        if op == '==': return l == r
        if op == '~=': return l != r
        if op == '<':  return l < r
        if op == '>':  return l > r
        if op == '<=': return l <= r
        if op == '>=': return l >= r
        if op == 'and': return l if not self.truthy(l) else r
        if op == 'or':  return l if self.truthy(l) else r
        if op == '&':   return int(l) & int(r)
        if op == '|':   return int(l) | int(r)
        if op == '^':   return int(l) ^ int(r)
        if op == '<<':  return int(l) << int(r)
        if op == '>>':  return int(l) >> int(r)
        raise LepError(f"Unknown operator: {op}")

    def _index_get(self, obj: Any, idx: Any, line: int = 0) -> Any:
        if isinstance(obj, str):
            # 1-based indexing
            i = int(idx)
            if i < 0:
                i = len(obj) + i + 1
            try:
                return obj[i - 1]
            except IndexError:
                return None
        if isinstance(obj, list):
            i = int(idx)
            if i < 0:
                i = len(obj) + i + 1
            try:
                return obj[i - 1]
            except IndexError:
                return None
        if isinstance(obj, dict):
            return obj.get(idx)
        if isinstance(obj, LepInstance):
            val = obj._fields.get(idx)
            if val is None:
                val = obj.get_method(idx)
            return val
        raise LepError(f"Line {line}: cannot index {self._type_name(obj)}")

    def _slice_get(self, obj: Any, start: Any, stop: Any, step: Any, line: int = 0) -> Any:
        # Convert 1-based inclusive Leper indices to 0-based Python slice
        def _conv_start(i, length):
            if i is None:
                return None
            i = int(i)
            return (length + i) if i < 0 else (i - 1)

        def _conv_stop(i, length):
            if i is None:
                return None
            i = int(i)
            return (length + i + 1) if i < 0 else i  # inclusive -> exclusive

        if isinstance(obj, (str, list)):
            length = len(obj)
            s  = _conv_start(start, length)
            e  = _conv_stop(stop, length)
            st = int(step) if step is not None else None
            if st is None:
                return obj[s:e]
            return obj[s:e:st]
        raise LepError(f"Line {line}: cannot slice {self._type_name(obj)}")

    def _member_get(self, obj: Any, name: str, env: Environment, line: int = 0) -> Any:
        if isinstance(obj, dict):
            if name in obj:
                return obj[name]
            return None
        if isinstance(obj, LepInstance):
            # Check fields first, then methods
            if name in obj._fields:
                return obj._fields[name]
            method = obj.get_method(name)
            if method is not None:
                # Return a bound method
                return _BoundMethod(obj, method, self)
            return None
        if isinstance(obj, LepClass):
            if name in obj.methods:
                return obj.methods[name]
            if name in obj.fields:
                return obj.fields[name]
            return None
        if isinstance(obj, LepFunction):
            return None
        raise LepError(f"Line {line}: cannot get member '{name}' of {self._type_name(obj)}")

    def _eval_call(self, node: CallNode, env: Environment) -> Any:
        fn = self.eval(node.callee, env)
        args = []
        for a in node.args:
            val = self.eval(a, env)
            if isinstance(a, VarArgNode) and isinstance(val, list):
                args.extend(val)
            else:
                args.append(val)
        return self._call_function(fn, args, env, node.line)

    def _eval_method_call(self, node: MethodCallNode, env: Environment) -> Any:
        obj = self.eval(node.obj, env)
        args = [self.eval(a, env) for a in node.args]

        # String method dispatch
        if isinstance(obj, str):
            return self._string_method(obj, node.method, args, node.line)

        # List method dispatch
        if isinstance(obj, list):
            return self._list_method(obj, node.method, args, node.line)

        # Dict method dispatch
        if isinstance(obj, dict):
            method = obj.get(node.method)
            if callable(method) or isinstance(method, LepFunction):
                return self._call_function(method, args, env, node.line)
            raise LepError(f"Line {node.line}: table has no method '{node.method}'")

        # Instance method dispatch
        if isinstance(obj, LepInstance):
            method = obj.get_method(node.method)
            if method is None:
                # check fields for callable
                method = obj._fields.get(node.method)
            if method is None:
                raise LepError(f"Line {node.line}: '{obj.__lep_class__.name}' has no method '{node.method}'")
            return self._call_function(method, [obj] + args, env, node.line)
        
        # Python object fallback (e.g. TextIOWrapper from io.open)
        if hasattr(obj, node.method):
            attr = getattr(obj, node.method)
            if callable(attr):
                try:
                    # Translate Lua-style io read modes to Python equivalents
                    if node.method == 'read' and args:
                        mode = args[0]
                        if mode in ('*a', '*all', 'a'):
                            args = []          # read() with no args reads all
                        elif mode in ('*l', '*line', 'l'):
                            args = [-1]        # readline behaviour via read(-1) fallback
                        elif mode in ('*n', 'n'):
                            args = []          # read all, caller parses number
                    return attr(*args)
                except Exception as e:
                    raise LepError(f"Line {node.line}: {e}")

        raise LepError(f"Line {node.line}: cannot call method '{node.method}' on {self._type_name(obj)}")

    def _string_method(self, s: str, method: str, args: list, line: int) -> Any:
        lib = self.global_env.vars.get('string', {})
        if method in lib:
            return lib[method]([s] + args)
        # Python fallback
        try:
            attr = getattr(s, method)
            if callable(attr):
                return attr(*args)
        except AttributeError:
            pass
        raise LepError(f"Line {line}: string has no method '{method}'")

    def _list_method(self, lst: list, method: str, args: list, line: int) -> Any:
        tbl_lib = self.global_env.vars.get('table', {})
        if method in tbl_lib:
            return tbl_lib[method]([lst] + args)
        # Direct Python list methods
        if method == 'append' or method == 'push':
            lst.append(args[0] if args else None)
            return None
        if method == 'pop':
            return lst.pop(int(args[0]) - 1 if args else -1)
        if method == 'len' or method == 'size':
            return len(lst)
        raise LepError(f"Line {line}: list has no method '{method}'")

    def _instantiate(self, cls: LepClass, args: list, env: Environment) -> LepInstance:
        inst = LepInstance(cls)
        # Call __init__ / init / new if present
        for init_name in ('__init__', 'init', 'new'):
            method = inst.get_method(init_name)
            if method:
                self._call_function(method, [inst] + args, env)
                break
        return inst

    def _call_function(self, fn: Any, args: list, env: Optional[Environment], line: int = 0) -> Any:
        if isinstance(fn, _BoundMethod):
            return fn.call(args, env)
        if callable(fn):
            try:
                return fn(args, env)
            except TypeError:
                try:
                    return fn(args)
                except Exception as e:
                    raise LepError(str(e))
        if isinstance(fn, LepFunction):
            call_env = Environment(fn.closure)
            for i, (pname, _) in enumerate(fn.params):
                call_env.set_local(pname, args[i] if i < len(args) else None)
            if fn.variadic:
                call_env.set_local('...', args[len(fn.params):])
            try:
                self.run(fn.body, call_env)
                return None
            except ReturnSignal as r:
                if len(r.values) == 1:
                    return r.values[0]
                return r.values if r.values else None
        raise LepError(f"Line {line}: '{self._display(fn)}' is not callable")

    # ── Type checking ─────────────────────────────────────────────────────────

    def check_types(self, stmts):
        # Basic static checks for annotated locals
        errors = []
        def check_stmt(s):
            if isinstance(s, AssignNode) and s.type_anns:
                for target, ann, val_node in zip(s.targets, s.type_anns, s.values):
                    if ann is None:
                        continue
                    inferred = None
                    if isinstance(val_node, NumberNode): inferred = 'number'
                    elif isinstance(val_node, StringNode): inferred = 'string'
                    elif isinstance(val_node, BoolNode): inferred = 'bool'
                    elif isinstance(val_node, NilNode): inferred = 'null'
                    if inferred and inferred != ann:
                        name = target.name if isinstance(target, NameNode) else '?'
                        errors.append(f"Type error: '{name}' annotated as {ann} but assigned {inferred}")
            elif isinstance(s, IfNode):
                for st in s.body: check_stmt(st)
                for _, eb in s.elseifs:
                    for st in eb: check_stmt(st)
                if s.else_body:
                    for st in s.else_body: check_stmt(st)
            elif isinstance(s, (WhileNode, ForNumNode, ForInNode, RepeatNode)):
                for st in s.body: check_stmt(st)
        for st in stmts:
            if isinstance(st, list):
                for s in st: check_stmt(s)
            else:
                check_stmt(st)
        if errors:
            raise TypeError('\n'.join(errors))

    # ── Display / utility ────────────────────────────────────────────────────

    def truthy(self, val: Any) -> bool:
        return val is not None and val is not False

    def _type_name(self, val: Any) -> str:
        if val is None:         return 'null'
        if isinstance(val, bool): return 'bool'
        if isinstance(val, int):  return 'int'
        if isinstance(val, float): return 'float'
        if isinstance(val, str):  return 'string'
        if isinstance(val, list): return 'list'
        if isinstance(val, dict): return 'table'
        if isinstance(val, LepFunction): return 'function'
        if isinstance(val, LepClass):    return 'class'
        if isinstance(val, LepInstance): return val.__lep_class__.name
        if isinstance(val, LepCoroutine): return 'coroutine'
        if callable(val):                return 'function'
        return type(val).__name__

    def _to_number(self, val: Any) -> Any:
        if val is None:           return None
        if isinstance(val, bool): return int(val)
        if isinstance(val, (int, float)): return val
        if isinstance(val, str):
            try:
                return int(val)
            except ValueError:
                try:
                    return float(val)
                except ValueError:
                    return None
        return None

    def _display(self, val: Any) -> str:
        if val is None:   return 'null'
        if val is True:   return 'true'
        if val is False:  return 'false'
        if isinstance(val, float) and val == int(val): return str(int(val))
        if isinstance(val, list):
            return '[' + ', '.join(self._display(x) for x in val) + ']'
        if isinstance(val, dict):
            items = ', '.join(f'{self._display(k)}: {self._display(v)}' for k, v in val.items())
            return '{' + items + '}'
        return str(val)

    def _repr(self, val: Any) -> str:
        if isinstance(val, str):
            return '"' + val.replace('"', '\\"') + '"'
        return self._display(val)


class _BoundMethod:
    """A method bound to an instance."""
    def __init__(self, instance: LepInstance, method: LepFunction, interp: Interpreter):
        self.instance = instance
        self.method = method
        self.interp = interp

    def call(self, args: list, env: Optional[Environment]) -> Any:
        return self.interp._call_function(self.method, [self.instance] + args, env)

    def __call__(self, args, env=None):
        return self.call(args, env)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def run_file(path: str) -> None:
    with open(path) as f:
        code = f.read()
    try:
        tokens = tokenize(code)
        parser = Parser(tokens)
        ast = parser.parse()
        interp = Interpreter()
        interp.cwd = os.path.dirname(os.path.abspath(path)) or os.getcwd()
        try:
            interp.check_types(ast)
        except TypeError as e:
            print(f"[Leper TypeError] {e}", file=sys.stderr)
            sys.exit(1)
        interp.run(ast)
    except LepError as e:
        print(f"[Leper Error] {e.value}", file=sys.stderr)
        sys.exit(1)
    except ParseError as e:
        print(f"[Leper ParseError] {e}", file=sys.stderr)
        sys.exit(1)
    except (NameError, TypeError, RuntimeError) as e:
        print(f"[Leper Error] {e}", file=sys.stderr)
        sys.exit(1)


REPL_VERSION = "Leper v2.0 Advanced"

def repl() -> None:
    print(f"{REPL_VERSION} — type 'exit' or Ctrl+D to quit, ':help' for commands")
    interp = Interpreter()
    buffer: Optional[str] = None

    def _run_code(code: str) -> None:
        tokens = tokenize(code)
        parser = Parser(tokens)
        ast = parser.parse()
        try:
            interp.check_types(ast)
        except TypeError as e:
            print(f'[Leper TypeError] {e}')
            return
        # In REPL mode, if the last statement is a bare expression, print its value
        result_holder = [None]
        if ast:
            last = ast[-1]
            if not isinstance(last, (AssignNode, AugAssignNode, PrintNode,
                                      IfNode, WhileNode, ForNumNode, ForInNode,
                                      RepeatNode, FunctionNode, ClassNode,
                                      ImportNode, ExportNode, ReturnNode,
                                      BreakNode, ContinueNode, TryNode, ThrowNode)):
                # Wrap to capture the value
                orig_last = ast[-1]
                def _eval_last():
                    try:
                        val = interp.eval(orig_last, interp.global_env)
                        result_holder[0] = val
                    except Exception:
                        pass
                interp.run(ast[:-1])
                _eval_last()
                if result_holder[0] is not None:
                    print(interp._display(result_holder[0]))
                return
        interp.run(ast)
        interp.run(ast)

    while True:
        try:
            prompt = '.. ' if buffer else '>> '
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print('\nBye!')
            break

        if line.strip() in ('exit', 'quit'):
            print('Bye!')
            break

        # REPL commands
        if line.startswith(':'):
            parts = line[1:].split(' ', 1)
            cmd = parts[0]
            arg = parts[1].strip() if len(parts) > 1 else ''

            if cmd == 'help':
                print("""\
REPL commands:
  :help             this help
  :run <path>       run a .lpr/.leper file
  :load <path>      load file into buffer (execute on empty line)
  :save <path>      enter write mode; end with line containing '.end'
  :cat  <path>      display file contents
  :edit <path>      line editor
  :ls  [path]       list directory
  :mkdir <path>     make directory
  :cd <path>        change directory
  :pwd              print working directory
  :env              dump global variables
  :clear            clear the screen
  :reset            reset the interpreter
  exit / quit       exit the REPL
""")
            elif cmd == 'run':
                if not arg:
                    print('Usage: :run path')
                else:
                    try:
                        with open(arg) as f:
                            code = f.read()
                        _run_code(code)
                    except Exception as e:
                        print(f'[Leper Error] {e}')
            elif cmd == 'load':
                if not arg:
                    print('Usage: :load path')
                else:
                    try:
                        with open(arg) as f:
                            buffer = f.read()
                        print(f'Loaded {arg} into buffer — press Enter on empty line to run')
                    except Exception as e:
                        print(f'[Leper Error] {e}')
            elif cmd in ('save', 'write'):
                if not arg:
                    print('Usage: :save path')
                else:
                    print("Enter code; end with a line containing '.end'")
                    lines = []
                    while True:
                        try:
                            ln = input()
                            if ln.strip() == '.end':
                                break
                            lines.append(ln)
                        except (EOFError, KeyboardInterrupt):
                            break
                    try:
                        dirname = os.path.dirname(arg)
                        if dirname:
                            os.makedirs(dirname, exist_ok=True)
                        with open(arg, 'w') as f:
                            f.write('\n'.join(lines))
                        print(f'Wrote {arg}')
                    except Exception as e:
                        print(f'[Leper Error] {e}')
            elif cmd in ('cat', 'view'):
                if not arg:
                    print('Usage: :cat path')
                else:
                    try:
                        with open(arg) as f:
                            print(f'\n--- {arg} ---\n{f.read()}\n--- END ---')
                    except Exception as e:
                        print(f'[Leper Error] {e}')
            elif cmd == 'ls':
                p = arg or '.'
                try:
                    for item in sorted(os.listdir(p)):
                        full = os.path.join(p, item)
                        tag = '/' if os.path.isdir(full) else ''
                        print(item + tag)
                except Exception as e:
                    print(f'[Leper Error] {e}')
            elif cmd == 'mkdir':
                if not arg:
                    print('Usage: :mkdir path')
                else:
                    try:
                        os.makedirs(arg, exist_ok=True)
                        print('ok')
                    except Exception as e:
                        print(f'[Leper Error] {e}')
            elif cmd == 'cd':
                if not arg:
                    print('Usage: :cd path')
                else:
                    try:
                        os.chdir(arg)
                        interp.cwd = os.getcwd()
                        print(os.getcwd())
                    except Exception as e:
                        print(f'[Leper Error] {e}')
            elif cmd == 'pwd':
                print(os.getcwd())
            elif cmd == 'env':
                for k, v in sorted(interp.global_env.vars.items()):
                    if not callable(v) and not isinstance(v, dict):
                        print(f'  {k} = {interp._display(v)}')
            elif cmd == 'clear':
                os.system('clear' if os.name != 'nt' else 'cls')
            elif cmd == 'reset':
                interp = Interpreter()
                print('Interpreter reset.')
            elif cmd == 'edit':
                if not arg:
                    print('Usage: :edit path')
                else:
                    _repl_edit(arg)
            else:
                print(f'Unknown command: {cmd}. Try :help')
            continue

        # Code execution
        if buffer is None:
            # Try single-line execution
            if line.strip() == '':
                continue
            try:
                _run_code(line)
            except ParseError:
                buffer = line
            except LepError as e:
                print(f'[Leper Error] {e.value}')
            except Exception as e:
                print(f'[Leper Error] {e}')
        else:
            if line.strip() == '':
                # Execute buffered block
                code = buffer
                buffer = None
                try:
                    _run_code(code)
                except LepError as e:
                    print(f'[Leper Error] {e.value}')
                except ParseError as e:
                    print(f'[Leper ParseError] {e}')
                except Exception as e:
                    print(f'[Leper Error] {e}')
            else:
                buffer += '\n' + line


def _repl_edit(path: str) -> None:
    lines = []
    if os.path.exists(path):
        try:
            with open(path) as f:
                lines = f.read().splitlines()
        except Exception as e:
            print(f'[Leper Error] {e}')
            return
    else:
        print('File does not exist — creating new')

    print("Editor: 'p' print, 'r N text' replace line N, 'a N text' insert after N, 'd N' delete, 'w' save, 'x' save+exit, 'q' quit")
    while True:
        try:
            cmdline = input('edit> ')
        except (EOFError, KeyboardInterrupt):
            print('\nExiting editor (no save)')
            break
        if not cmdline:
            continue
        parts = cmdline.split(' ', 2)
        c = parts[0]
        if c in ('p', 'print'):
            for i, ln in enumerate(lines, 1):
                print(f'{i:4}: {ln}')
        elif c == 'r' and len(parts) >= 3:
            try:
                n = int(parts[1])
                if 1 <= n <= len(lines):
                    lines[n-1] = parts[2]
                else:
                    print('Line out of range')
            except ValueError:
                print('Invalid line number')
        elif c == 'a' and len(parts) >= 3:
            try:
                n = int(parts[1])
                if 0 <= n <= len(lines):
                    lines.insert(n, parts[2])
                else:
                    print('Line out of range')
            except ValueError:
                print('Invalid line number')
        elif c == 'd' and len(parts) >= 2:
            try:
                n = int(parts[1])
                if 1 <= n <= len(lines):
                    lines.pop(n-1)
                else:
                    print('Line out of range')
            except ValueError:
                print('Invalid line number')
        elif c in ('w', 'save'):
            try:
                d = os.path.dirname(path)
                if d:
                    os.makedirs(d, exist_ok=True)
                with open(path, 'w') as f:
                    f.write('\n'.join(lines) + '\n')
                print(f'Wrote {path}')
            except Exception as e:
                print(f'[Leper Error] {e}')
        elif c == 'x':
            try:
                d = os.path.dirname(path)
                if d:
                    os.makedirs(d, exist_ok=True)
                with open(path, 'w') as f:
                    f.write('\n'.join(lines) + '\n')
                print(f'Wrote {path}')
            except Exception as e:
                print(f'[Leper Error] {e}')
            break
        elif c in ('q', 'quit'):
            print('Quit without saving')
            break
        else:
            print('Unknown edit command')


# ─────────────────────────────────────────────────────────────────────────────
# VS EDITOR — GUI TAB WINDOW
# ─────────────────────────────────────────────────────────────────────────────

def _launch_vs_window(path: str) -> None:
    """Open a real tkinter editor tab for the given file path."""
    if not _TK_AVAILABLE:
        print(f"[vs] tkinter not available — falling back to terminal editor")
        return

    import os

    # ── Colours (dark theme matching LepTerm) ─────────────────────────────
    BG        = "#1e1e2e"
    BG_LINE   = "#181825"
    FG        = "#cdd6f4"
    ACCENT    = "#89b4fa"
    YELLOW    = "#f9e2af"
    GREEN     = "#a6e3a1"
    RED       = "#f38ba8"
    MAGENTA   = "#cba6f7"
    CYAN      = "#89dceb"
    COMMENT   = "#6c7086"
    GUTTER_BG = "#181825"
    GUTTER_FG = "#585b70"
    CUR_LINE  = "#313244"
    STATUS_BG = "#11111b"

    KW = {
        "local","function","end","if","then","else","elseif","while","do",
        "for","in","return","break","continue","true","false","null","and",
        "or","not","class","extends","new","self","try","catch","finally",
        "throw","repeat","until","export","import",
    }

    root = tk.Tk()
    root.title(f"LepEdit — {os.path.basename(path)}")
    root.configure(bg=BG)
    root.geometry("1000x650")

    # ── Fonts ──────────────────────────────────────────────────────────────
    try:
        mono = tkfont.Font(family="Cascadia Code", size=12)
    except Exception:
        try:
            mono = tkfont.Font(family="Courier New", size=12)
        except Exception:
            mono = tkfont.Font(family="Courier", size=12)

    # ── Tab bar ────────────────────────────────────────────────────────────
    tab_frame = tk.Frame(root, bg=STATUS_BG, height=32)
    tab_frame.pack(fill="x", side="top")

    tab_label = tk.Label(
        tab_frame,
        text=f"  ✦ {os.path.basename(path)}  ✕",
        bg=ACCENT, fg=BG,
        font=mono, padx=8, pady=4,
        cursor="arrow",
    )
    tab_label.pack(side="left", padx=(4, 0), pady=2)

    # ── Main editor area ───────────────────────────────────────────────────
    editor_frame = tk.Frame(root, bg=BG)
    editor_frame.pack(fill="both", expand=True)

    # Gutter (line numbers)
    gutter = tk.Text(
        editor_frame,
        width=5, bg=GUTTER_BG, fg=GUTTER_FG,
        font=mono, state="disabled",
        relief="flat", bd=0,
        highlightthickness=0,
        selectbackground=GUTTER_BG,
        cursor="arrow",
        padx=4,
    )
    gutter.pack(side="left", fill="y")

    # Scrollbar
    scrollbar = tk.Scrollbar(editor_frame)
    scrollbar.pack(side="right", fill="y")

    # Main text widget
    text = tk.Text(
        editor_frame,
        bg=BG, fg=FG,
        insertbackground=ACCENT,
        font=mono,
        relief="flat", bd=0,
        undo=True,
        wrap="none",
        highlightthickness=0,
        selectbackground="#45475a",
        padx=8, pady=4,
        yscrollcommand=scrollbar.set,
    )
    text.pack(side="left", fill="both", expand=True)
    scrollbar.config(command=_sync_scroll(text, gutter))

    # ── Status bar ─────────────────────────────────────────────────────────
    status_bar = tk.Frame(root, bg=STATUS_BG, height=24)
    status_bar.pack(fill="x", side="bottom")

    status_left = tk.Label(
        status_bar, text=f"  {path}", bg=STATUS_BG, fg=ACCENT,
        font=mono, anchor="w",
    )
    status_left.pack(side="left")

    status_right = tk.Label(
        status_bar, text="Ln 1, Col 1  |  ready  ", bg=STATUS_BG, fg=COMMENT,
        font=mono, anchor="e",
    )
    status_right.pack(side="right")

    # ── Syntax highlighting tags ───────────────────────────────────────────
    text.tag_configure("keyword",  foreground=ACCENT)
    text.tag_configure("string",   foreground=YELLOW)
    text.tag_configure("number",   foreground=MAGENTA)
    text.tag_configure("comment",  foreground=COMMENT)
    text.tag_configure("operator", foreground=CYAN)
    text.tag_configure("curline",  background=CUR_LINE)

    import re as _re

    def highlight_all(event=None):
        text.tag_remove("keyword",  "1.0", "end")
        text.tag_remove("string",   "1.0", "end")
        text.tag_remove("number",   "1.0", "end")
        text.tag_remove("comment",  "1.0", "end")
        text.tag_remove("operator", "1.0", "end")
        src = text.get("1.0", "end")
        # Comments
        for m in _re.finditer(r"[\"'][^\"']*[\"'"]", src):
            s, e = _char_to_idx(src, m.start()), _char_to_idx(src, m.end())
            text.tag_add("comment", s, e)
        # Strings
        for m in _re.finditer(r"[\"'][^\"']*[\"'"]", src):
            s, e = _char_to_idx(src, m.start()), _char_to_idx(src, m.end())
            text.tag_add("string", s, e)
        # Numbers
        for m in _re.finditer(r"[\"'][^\"']*[\"'"]", src):
            s, e = _char_to_idx(src, m.start()), _char_to_idx(src, m.end())
            text.tag_add("number", s, e)
        # Keywords
        for m in _re.finditer(r"[\"'][^\"']*[\"'"]", src):
            s, e = _char_to_idx(src, m.start()), _char_to_idx(src, m.end())
            text.tag_add("keyword", s, e)
        # Operators
        for m in _re.finditer(r"[+\-*/=~<>#&|^%]", src):
            s, e = _char_to_idx(src, m.start()), _char_to_idx(src, m.end())
            text.tag_add("operator", s, e)
        update_gutter()

    def _char_to_idx(src, pos):
        line = src[:pos].count("\n") + 1
        col  = pos - src[:pos].rfind("\n") - 1
        return f"{line}.{col}"

    def update_gutter(*_):
        gutter.config(state="normal")
        gutter.delete("1.0", "end")
        total = int(text.index("end-1c").split(".")[0])
        gutter.insert("end", "\n".join(str(i) for i in range(1, total + 1)))
        gutter.config(state="disabled")

    def update_curline(event=None):
        text.tag_remove("curline", "1.0", "end")
        line = text.index("insert").split(".")[0]
        text.tag_add("curline", f"{line}.0", f"{line}.end+1c")
        # Update status
        pos = text.index("insert")
        ln, col = pos.split(".")
        status_right.config(text=f"Ln {ln}, Col {int(col)+1}  |  {os.path.basename(path)}  ")

    def on_change(event=None):
        highlight_all()
        update_curline()

    def _sync_scroll(txt, gut):
        def _scroll(*args):
            txt.yview(*args)
            gut.yview(*args)
        return _scroll

    def on_yscroll(first, last):
        scrollbar.set(first, last)
        gutter.yview_moveto(first)

    text.configure(yscrollcommand=on_yscroll)

    # ── File load ──────────────────────────────────────────────────────────
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                content = f.read()
            text.insert("1.0", content)
        except Exception as ex:
            text.insert("1.0", f"-- [vs] could not open file: {ex}")
    else:
        text.insert("1.0", "")

    highlight_all()
    update_curline()

    # ── Keybindings ────────────────────────────────────────────────────────
    def save_file(event=None):
        try:
            content = text.get("1.0", "end-1c")
            with open(path, "w") as f:
                f.write(content)
            status_right.config(text=f"  saved!  |  {os.path.basename(path)}  ")
            root.after(2000, update_curline)
        except Exception as ex:
            status_right.config(text=f"  save FAILED: {ex}  ")
        return "break"

    text.bind("<KeyRelease>", on_change)
    text.bind("<ButtonRelease-1>", update_curline)
    text.bind("<Control-s>", save_file)
    text.bind("<Control-S>", save_file)

    # Close tab button
    tab_label.bind("<Button-1>", lambda e: root.destroy() if "✕" in tab_label.cget("text") else None)

    # Ctrl+W closes
    root.bind("<Control-w>", lambda e: root.destroy())
    root.bind("<Control-W>", lambda e: root.destroy())

    text.focus_set()
    root.mainloop()


if __name__ == '__main__':
    if len(sys.argv) > 1:
        run_file(sys.argv[1])
    else:
        repl()