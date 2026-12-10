#!/usr/bin/env python3
"""ace-lint: catch known ACE authoring traps in .msgflow / .subflow / .esql files.

Every rule here comes from a mistake that was hit for real and is written up in
ReviewChecklist.md or LEARNINGS.md. The rules are mechanical: they find patterns that are
wrong (or very likely wrong) without building or deploying anything. Passing ace-lint does
NOT mean a flow works; it means it avoids the traps we already know about. Still run
`mqsicreatebar -cleanBuild` and a runtime test before calling something tested.

Usage:
  ace-lint.py PATH [PATH...]     lint projects, folders or single files (recursive)
  ace-lint.py --rules            list every rule with its reason
  ace-lint.py --no-warn PATH     show errors only

Deliberately-wrong examples can be listed in a .ace-lint-ignore file (see load_ignores).

Exit code: 1 if any ERROR was found, else 0 (warnings never fail the run).

Optional: if an ACE install is found (MQSI_BASE_FILEPATH, or /opt/IBM/ace-*), node terminal
names are checked against the product's own node definitions (rule F-TERM).

Adding a rule: write a function that takes a Flow (or EsqlFile) and yields Finding(...),
then decorate it with @flow_rule / @esql_rule. Keep the docstring: it is the rule's help text.
"""
import glob, os, re, sys, zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

# --------------------------------------------------------------------------------------------
# Plumbing: findings, rule registry, file model
# --------------------------------------------------------------------------------------------

@dataclass
class Finding:
    rule: str
    severity: str          # 'error' or 'warn'
    path: str
    line: int
    message: str

FLOW_RULES, ESQL_RULES = [], []

def flow_rule(rule_id, severity):
    def deco(fn):
        fn.rule_id, fn.severity = rule_id, severity
        FLOW_RULES.append(fn)
        return fn
    return deco

def esql_rule(rule_id, severity):
    def deco(fn):
        fn.rule_id, fn.severity = rule_id, severity
        ESQL_RULES.append(fn)
        return fn
    return deco

XMI = '{http://www.omg.org/XMI}'

@dataclass
class Node:
    id: str
    type: str              # e.g. 'ComIbmMQOutput' (or 'MySubflow' for a subflow instance)
    label: str
    attrs: dict
    elem: ET.Element
    line: int

@dataclass
class Flow:
    path: str
    text: str
    nodes: dict = field(default_factory=dict)          # id -> Node
    conns: list = field(default_factory=list)          # (srcId, srcTerm, dstId, dstTerm)
    xmlns: dict = field(default_factory=dict)          # prefix -> uri, from the root element

    def line_of(self, needle):
        i = self.text.find(needle)
        return self.text.count('\n', 0, i) + 1 if i >= 0 else 0

    def of_type(self, *types):
        return [n for n in self.nodes.values() if n.type in types]

    def out_conns(self, node, terminal=None):
        return [c for c in self.conns if c[0] == node.id and (terminal is None or c[1] == terminal)]

    def downstream(self, node):
        """All nodes reachable from `node` (any terminal)."""
        seen, todo = set(), [node.id]
        while todo:
            current = todo.pop()
            for src, _, dst, _ in self.conns:
                if src == current and dst not in seen:
                    seen.add(dst)
                    todo.append(dst)
        return [self.nodes[i] for i in seen if i in self.nodes]

@dataclass
class Module:
    name: str
    kind: str              # COMPUTE, FILTER, DATABASE, DATABASEEVENT, ...
    body: str
    line: int

@dataclass
class EsqlFile:
    path: str
    text: str
    modules: list = field(default_factory=list)

def load_flow(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    flow = Flow(path, text)
    root_tag = re.search(r'<ecore:EPackage\b[^>]*>', text, re.S)      # skip <?xml?> and leading comments
    flow.xmlns = dict(re.findall(r'xmlns:([\w.]+)="([^"]*)"', root_tag.group(0) if root_tag else ''))
    root = ET.fromstring(text.encode('utf-8'))
    for e in root.iter('nodes'):
        t = e.get(XMI + 'type', '')
        ntype = t.split('.')[0] if t else ''
        tr = e.find('translation')
        label = (tr.get('string') or tr.get('key') or '') if tr is not None else ''
        nid = e.get(XMI + 'id', '')
        attrs = {k: v for k, v in e.attrib.items() if not k.startswith(XMI)}
        flow.nodes[nid] = Node(nid, ntype, label, attrs, e, flow.line_of(f'xmi:id="{nid}"'))
    for e in root.iter('connections'):
        st = e.get('sourceTerminalName', '')
        dt = e.get('targetTerminalName', '')
        flow.conns.append((e.get('sourceNode'), st.split('.', 1)[1] if '.' in st else st,
                           e.get('targetNode'), dt.split('.', 1)[1] if '.' in dt else dt))
    return flow

def strip_comments(sql):
    """Blank out ESQL comments and string literals, keeping line numbers."""
    out, i, n = [], 0, len(sql)
    while i < n:
        if sql.startswith('--', i):
            j = sql.find('\n', i); j = n if j < 0 else j
            out.append(' ' * (j - i)); i = j
        elif sql.startswith('/*', i):
            j = sql.find('*/', i + 2); j = n if j < 0 else j + 2
            out.append(re.sub(r'[^\n]', ' ', sql[i:j])); i = j
        elif sql[i] == "'":
            j = i + 1
            while j < n and not (sql[j] == "'" and not sql.startswith("''", j)):
                j += 2 if sql.startswith("''", j) else 1
            out.append("'" + re.sub(r'[^\n]', ' ', sql[i + 1:j]) + "'"); i = j + 1
        else:
            out.append(sql[i]); i += 1
    return ''.join(out)

def load_esql(path):
    raw = open(path, encoding='utf-8', errors='replace').read()
    text = strip_comments(raw)
    ef = EsqlFile(path, raw)
    for m in re.finditer(r'CREATE\s+(\w+)\s+MODULE\s+(\w+)(.*?)END\s+MODULE\s*;', text, re.S | re.I):
        ef.modules.append(Module(m.group(2), m.group(1).upper(), m.group(3),
                                 text.count('\n', 0, m.start()) + 1))
    ef.code = text                  # comment/string-free copy for whole-file rules
    return ef

def line_in(ef, offset_text, module=None):
    """Line number of the first occurrence of a regex within a module (or file)."""
    base = ef.code
    start = 0
    if module:
        start = base.find(module.body)
    m = re.search(offset_text, base[start:], re.I)
    return base.count('\n', 0, start + m.start()) + 1 if m else (module.line if module else 0)

# --------------------------------------------------------------------------------------------
# Node definitions from the ACE install (optional, for F-TERM)
# --------------------------------------------------------------------------------------------

def load_terminals():
    """{nodeType: set(terminal names)} from the ACE node-definitions jar, or {} if not found."""
    bases = [os.environ.get('MQSI_BASE_FILEPATH', '')] + sorted(glob.glob('/opt/IBM/ace-*'), reverse=True)
    for base in filter(None, bases):
        jars = glob.glob(os.path.join(base, 'tools/plugins/com.ibm.etools.mft.ibmnodes.definitions_*.jar'))
        if not jars:
            continue
        terms = {}
        with zipfile.ZipFile(jars[0]) as z:
            for name in z.namelist():
                if name.endswith('.msgnode') and '/' not in name:
                    body = z.read(name).decode('utf-8', 'replace')
                    terms[name[:-8]] = set(re.findall(r'(?:Out|In)Terminal\.(\w+)', body))
        return terms
    return {}

TERMINALS = {}

# --------------------------------------------------------------------------------------------
# Flow rules
# --------------------------------------------------------------------------------------------

@flow_rule('F-XMLNS', 'error')
def missing_namespace(flow):
    """Every node type used needs an xmlns:<Type>.msgnode declaration on the root element,
    otherwise the Toolkit cannot open the flow. (ReviewChecklist: Message flow nodes)"""
    for n in flow.nodes.values():
        t = n.elem.get(XMI + 'type', '').split(':')[0]
        if t and t not in flow.xmlns:
            yield Finding('', '', flow.path, n.line, f'node "{n.label}" uses {t} but the root has no xmlns:{t}')

@flow_rule('F-DUPLABEL', 'error')
def duplicate_labels(flow):
    """Node labels must be unique within a flow, across node types. (ReviewChecklist: Node labels)"""
    seen = {}
    for n in flow.nodes.values():
        if n.label and n.label in seen:
            yield Finding('', '', flow.path, n.line, f'label "{n.label}" is used by more than one node')
        seen[n.label] = n

@flow_rule('F-TERM', 'error')
def unknown_terminal(flow):
    """A connection uses a terminal the node type does not have (e.g. Validate has no `out`,
    only `match`/`failure`). Needs an ACE install; dynamic terminals declared with
    <outTerminals dynamic="true"> are allowed. (LEARNINGS: Flow-control nodes)"""
    if not TERMINALS:
        return
    for src, st, dst, dt in flow.conns:
        node = flow.nodes.get(src)
        if not node or node.type not in TERMINALS:
            continue      # subflow instance or unknown type
        dynamic = {o.get('terminalNodeID') for o in node.elem.findall('outTerminals')}
        if st not in TERMINALS[node.type] and st not in dynamic:
            ok = ', '.join(sorted(TERMINALS[node.type] - {'in'}))
            yield Finding('', '', flow.path, node.line,
                          f'"{node.label}" ({node.type}) has no terminal "{st}"; it has: {ok}')

@flow_rule('F-DOMAIN', 'error')
def deprecated_domain_attr(flow):
    """Input/parser nodes set the parse domain with messageDomainProperty=. The old
    messageDomain= is silently ignored at runtime, so the body stays unparsed. HTTP Request:
    responseDomainProperty= is likewise ignored. (ReviewChecklist: MQ Input / HTTP Request)"""
    for n in flow.nodes.values():
        if 'messageDomain' in n.attrs and n.type in (
                'ComIbmMQInput', 'ComIbmWSInput', 'ComIbmFileInput', 'ComIbmFileRead', 'ComIbmMQGet',
                'ComIbmWSRequest', 'ComIbmRESTRequest', 'ComIbmTCPIPServerInput', 'ComIbmTCPIPClientInput'):
            yield Finding('', '', flow.path, n.line, f'"{n.label}" uses messageDomain=; use messageDomainProperty=')
        if 'responseDomainProperty' in n.attrs:
            yield Finding('', '', flow.path, n.line, f'"{n.label}" uses responseDomainProperty= (ignored); use messageDomainProperty=')

@flow_rule('F-REPLYTOQ', 'error')
def replytoq_needs_request(flow):
    """MQOutput ignores replyToQ unless request="true" is also set; the responder then fails
    with BIP2642E (no ReplyToQ). (ReviewChecklist: MQ Output node; LEARNINGS: Group nodes)"""
    for n in flow.of_type('ComIbmMQOutput'):
        if n.attrs.get('replyToQ') and n.attrs.get('request') != 'true':
            yield Finding('', '', flow.path, n.line, f'"{n.label}" sets replyToQ but not request="true"')

@flow_rule('F-RELPATH', 'error')
def relative_directory(flow):
    """File node directories must be absolute paths; relative paths fail at start with BIP3333E.
    (ReviewChecklist: File nodes)"""
    for n in flow.nodes.values():
        for a in ('inputDirectory', 'outputDirectory'):
            v = n.attrs.get(a, '')
            if v and not v.startswith(('/', '$', '{')) and not re.match(r'^[A-Za-z]:[\\/]', v):
                yield Finding('', '', flow.path, n.line, f'"{n.label}" {a}="{v}" is not an absolute path')

@flow_rule('F-DATANODE', 'error')
def data_insert_update_delete(flow):
    """DataInsert/DataUpdate/DataDelete take a graphical map, not ESQL: `ibmint package` crashes
    and mqsicreatebar reports "Unable to locate map". Use a Database node with a
    CREATE DATABASE MODULE instead. (LEARNINGS: Database node family)"""
    for n in flow.of_type('ComIbmDataInsert', 'ComIbmDataUpdate', 'ComIbmDataDelete'):
        yield Finding('', '', flow.path, n.line, f'"{n.label}" is a {n.type[6:]} node; use a Database node + DATABASE module')

@flow_rule('F-DBEXPR', 'error')
def database_module_reference(flow):
    """Database node `statement` points at a module's Main (esql://routine/#Mod.Main);
    DatabaseInput `databaseInputExpression` points at the module itself, with NO .Main.
    (LEARNINGS: Database node family)"""
    for n in flow.of_type('ComIbmDatabase'):
        v = n.attrs.get('statement', '')
        if v and not v.endswith('.Main'):
            yield Finding('', '', flow.path, n.line, f'"{n.label}" statement="{v}" should end in .Main')
    for n in flow.of_type('ComIbmDatabaseInput'):
        v = n.attrs.get('databaseInputExpression', '')
        if v.endswith('.Main'):
            yield Finding('', '', flow.path, n.line, f'"{n.label}" databaseInputExpression must not end in .Main')

@flow_rule('F-RCD', 'warn')
def rcd_failure_needs_immediate(flow):
    """ResetContentDescriptor only routes bad input to `failure` when validateTiming="immediate".
    With the default (on demand) the parse error surfaces later, in whichever node reads the
    body first. (LEARNINGS: Flow-control nodes)"""
    for n in flow.of_type('ComIbmResetContentDescriptor'):
        if flow.out_conns(n, 'failure') and n.attrs.get('validateTiming') != 'immediate':
            yield Finding('', '', flow.path, n.line, f'"{n.label}" wires failure but validateTiming is not "immediate"')

@flow_rule('F-CALLABLE', 'error')
def callable_invoke_target(flow):
    """CallableFlowInvoke/AsyncInvoke need targetApplication AND targetEndpointName, even when
    the target is in the same application. AsyncInvoke's correlator must match an
    AsyncResponse node. (LEARNINGS: Callable flows)"""
    for n in flow.of_type('ComIbmCallableFlowInvoke', 'ComIbmCallableFlowAsyncInvoke'):
        for a in ('targetApplication', 'targetEndpointName'):
            if not n.attrs.get(a):
                yield Finding('', '', flow.path, n.line, f'"{n.label}" has no {a}')
    responses = {n.attrs.get('asyncResponseCorrelator') for n in flow.of_type('ComIbmCallableFlowAsyncResponse')}
    for n in flow.of_type('ComIbmCallableFlowAsyncInvoke'):
        c = n.attrs.get('asyncResponseCorrelator')
        if c and c not in responses:
            yield Finding('', '', flow.path, n.line,
                          f'"{n.label}" correlator "{c}" has no CallableFlowAsyncResponse in this flow (fine only if it is in another flow)')

@flow_rule('F-FILEEXISTS', 'warn')
def fileexists_never_needs_cleanup(flow):
    """FileExists with deleteFileAction="never" leaves each file in place; unless something
    downstream deletes or moves it (e.g. FileRead fileDispositionAction=delete/moveToArchive*),
    the node blocks the whole directory (BIP9944S on every poll). (LEARNINGS: FileExists)"""
    for n in flow.of_type('ComIbmFileExists'):
        if n.attrs.get('deleteFileAction') != 'never':
            continue
        cleans = [d for d in flow.downstream(n) if d.type == 'ComIbmFileRead'
                  and d.attrs.get('fileDispositionAction', 'noAction') != 'noAction']
        if not cleans:
            yield Finding('', '', flow.path, n.line,
                          f'"{n.label}" deleteFileAction="never" with no downstream FileRead that deletes/moves the file')

@flow_rule('F-LOG', 'warn')
def log_node_values(flow):
    """Log node levels: only info and error are distinct (BIP10206I / BIP10205E); anything else
    falls back to info. Log4j logText resolves $Environment...$ placeholders only; $Root...$ is
    printed literally as {Root...}. (LEARNINGS: Log + Log4j)"""
    for n in flow.of_type('ComIbmLog'):
        if n.attrs.get('logLevel', '').lower() not in ('info', 'error', ''):
            yield Finding('', '', flow.path, n.line, f'"{n.label}" logLevel="{n.attrs["logLevel"]}" is logged as info')
    for n in flow.of_type('ComIbmLog4j'):
        if re.search(r'\$(Root|Body|LocalEnvironment)\b', n.attrs.get('logText', '')):
            yield Finding('', '', flow.path, n.line, f'"{n.label}" logText uses a non-Environment placeholder; only $Environment...$ resolves')

# --------------------------------------------------------------------------------------------
# ESQL rules
# --------------------------------------------------------------------------------------------

@esql_rule('E-RESERVED', 'error')
def reserved_variable_names(ef):
    """`out`, `in` and `keep` are ESQL reserved words: as variable or parameter names they break
    the Toolkit parser (ibmint and the runtime may still accept them). (feedback + LEARNINGS)"""
    for m in re.finditer(r'\bDECLARE\s+(out|in|keep)\b(?!\s*(REFERENCE|CHARACTER|INTEGER|BOOLEAN|DECIMAL|FLOAT|ROW|BLOB|DATE|TIME|TIMESTAMP)?\s*,)', ef.code, re.I):
        yield Finding('', '', ef.path, ef.code.count('\n', 0, m.start()) + 1, f'variable named "{m.group(1)}" (reserved word)')
    for m in re.finditer(r'\(\s*(?:IN|OUT|INOUT)\s+(out|in|keep)\s+\w', ef.code, re.I):
        yield Finding('', '', ef.path, ef.code.count('\n', 0, m.start()) + 1, f'parameter named "{m.group(1)}" (reserved word)')

@esql_rule('E-NOTESQL', 'error')
def not_esql(ef):
    """Things that look plausible but are not ESQL: RANDOM() (it is RAND()),
    CREATE OUTPUTROOT DOMAIN(...), and Properties.MessageDomain (no such field: the domain comes
    from the parser folder you create under OutputRoot). (ReviewChecklist: ESQL)"""
    checks = [(r'\bRANDOM\s*\(', 'RANDOM() does not exist; use RAND()'),
              (r'\bCREATE\s+OUTPUTROOT\b', 'CREATE OUTPUTROOT is not ESQL; use CREATE LASTCHILD OF OutputRoot DOMAIN(...)'),
              (r'Properties\s*\.\s*MessageDomain\b', 'Properties.MessageDomain does not exist')]
    for rx, msg in checks:
        for m in re.finditer(rx, ef.code, re.I):
            yield Finding('', '', ef.path, ef.code.count('\n', 0, m.start()) + 1, msg)

@esql_rule('E-LAST', 'warn')
def deprecated_last(ef):
    """[LAST] is deprecated; use [<]. (ReviewChecklist: ESQL)"""
    for m in re.finditer(r'\[\s*LAST\s*\]', ef.code, re.I):
        yield Finding('', '', ef.path, ef.code.count('\n', 0, m.start()) + 1, 'use [<] instead of [LAST]')

@esql_rule('E-HH', 'warn')
def twelve_hour_format(ef):
    """Timestamp format patterns should use HH (24-hour); hh is 12-hour and silently wrong after
    noon. (ReviewChecklist: ESQL)"""
    raw = ef.text
    for m in re.finditer(r"FORMAT\s+'([^']*)'", raw, re.I):
        if re.search(r'(?<!h)hh(?!h)', m.group(1)):
            yield Finding('', '', ef.path, raw.count('\n', 0, m.start()) + 1, f"format '{m.group(1)}' uses hh (12-hour); use HH")

@esql_rule('E-PROPAGATE', 'warn')
def propagate_without_return_false(ef):
    """A module that PROPAGATEs normally ends with RETURN FALSE; RETURN TRUE sends one more
    (often duplicate) message to `out`. (ReviewChecklist: ESQL)"""
    for mod in ef.modules:
        if re.search(r'\bPROPAGATE\b', mod.body, re.I) and not re.search(r'\bRETURN\s+FALSE\b', mod.body, re.I):
            yield Finding('', '', ef.path, mod.line, f'module {mod.name} PROPAGATEs but never RETURNs FALSE')

@esql_rule('E-MODROOT', 'error')
def wrong_root_for_module_kind(ef):
    """FILTER and DATABASE modules see the message as `Root` (and `LocalEnvironment`), not
    `InputRoot`/`OutputRoot`; using InputRoot fails at deploy time and takes the whole
    application down. (LEARNINGS: routing family, Database node family)"""
    for mod in ef.modules:
        if mod.kind in ('FILTER', 'DATABASE', 'DATABASEEVENT'):
            m = re.search(r'\b(InputRoot|OutputRoot|InputLocalEnvironment|OutputLocalEnvironment)\b', mod.body)
            if m:
                yield Finding('', '', ef.path, line_in(ef, r'\b' + m.group(1) + r'\b', mod),
                              f'{mod.kind} module {mod.name} uses {m.group(1)}; use Root / LocalEnvironment')

@esql_rule('E-DBEVENT', 'error')
def database_event_module_shape(ef):
    """A DATABASEEVENT module (DatabaseInput node) needs ReadEvents, BuildMessage, EndEvent and
    HandleDatabaseError (the Toolkit rejects it otherwise), and each event created in
    ReadEvents needs a `Key` field (ACE uses it to avoid re-dispatching). (LEARNINGS: Database)"""
    for mod in ef.modules:
        if mod.kind != 'DATABASEEVENT':
            continue
        for proc in ('ReadEvents', 'BuildMessage', 'EndEvent', 'HandleDatabaseError'):
            if not re.search(r'CREATE\s+PROCEDURE\s+' + proc + r'\s*\(', mod.body, re.I):
                yield Finding('', '', ef.path, mod.line, f'DATABASEEVENT module {mod.name} has no {proc} procedure')
        if not re.search(r'\.Key\b|AS\s+"?Key"?\b', mod.body):
            yield Finding('', '', ef.path, mod.line, f'DATABASEEVENT module {mod.name}: events never get a Key field')

# --------------------------------------------------------------------------------------------
# Cross-file rules (flow + its ESQL)
# --------------------------------------------------------------------------------------------

def cross_rules(flows, esqls):
    """C-MODULE: a node's esql:// reference must resolve to a module in the linted files.
    C-COMPUTEMODE: a Compute module that writes OutputLocalEnvironment / OutputDestination
    needs computeMode on its node (otherwise those writes are dropped); computeMode on a
    module that writes neither is unnecessary. (feedback: msgflow + ESQL rules)"""
    modules = {m.name: m for ef in esqls for m in ef.modules}
    for flow in flows:
        for n in flow.nodes.values():
            for attr in ('computeExpression', 'filterExpression', 'statement', 'databaseInputExpression'):
                ref = n.attrs.get(attr, '')
                if not ref.startswith('esql://'):
                    continue
                name = ref.split('#', 1)[-1]
                name = name[:-5] if name.endswith('.Main') else name
                mod = modules.get(name)
                if not mod:
                    yield Finding('C-MODULE', 'warn', flow.path, n.line,
                                  f'"{n.label}" refers to ESQL module {name}, not found in the linted files (fine if it is in a library)')
                    continue
                if n.type == 'ComIbmCompute':
                    writes_le = re.search(r'\bOutputLocalEnvironment\b|\bOutputDestination\b|\bOutputExceptionList\b', mod.body)
                    mode = n.attrs.get('computeMode')
                    if writes_le and not mode:
                        yield Finding('C-COMPUTEMODE', 'error', flow.path, n.line,
                                      f'"{n.label}": {name} writes {writes_le.group(0)} but the node has no computeMode (writes are dropped)')
                    elif mode and mode != 'message' and not writes_le and not re.search(r'\bEnvironment\b', mod.body):
                        yield Finding('C-COMPUTEMODE', 'warn', flow.path, n.line,
                                      f'"{n.label}": computeMode="{mode}" but {name} writes no LocalEnvironment/ExceptionList '
                                      '(reading InputLocalEnvironment does not need it); omit it')

# --------------------------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------------------------

def collect(paths):
    flows, esqls = [], []
    for p in paths:
        files = [p] if os.path.isfile(p) else [
            os.path.join(d, f) for d, _, fs in os.walk(p)
            if not any(x in d.split(os.sep) for x in ('.metadata', 'bin', 'run', 'gen'))
            for f in fs]
        for f in files:
            if f.endswith(('.msgflow', '.subflow')):
                flows.append(f)
            elif f.endswith('.esql'):
                esqls.append(f)
    return sorted(set(flows)), sorted(set(esqls))

def load_ignores(paths):
    """Read .ace-lint-ignore files found in the linted folders (and their parents).
    Each line: RULE-ID  path-glob  [node label]   e.g.  F-RCD  */control/CONTROL_MF.msgflow  reparse_as_json_on_demand
    Use it for flows that are WRONG ON PURPOSE (negative examples); say why in a comment."""
    import fnmatch
    rules, dirs = [], set()
    for p in paths:
        d = os.path.abspath(p if os.path.isdir(p) else os.path.dirname(p))
        while True:
            dirs.add(d)
            if os.path.dirname(d) == d: break
            d = os.path.dirname(d)
        if os.path.isdir(p):
            dirs.update(os.path.abspath(dp) for dp, _, fs in os.walk(p) if '.ace-lint-ignore' in fs)
    for d in dirs:
        f = os.path.join(d, '.ace-lint-ignore')
        if os.path.isfile(f):
            for line in open(f):
                parts = line.split('#', 1)[0].split(None, 2)
                if len(parts) >= 2:
                    rules.append((parts[0], parts[1], parts[2].strip() if len(parts) > 2 else None))
    def ignored(f):
        return any(r == f.rule and fnmatch.fnmatch(os.path.abspath(f.path), '*' + g.lstrip('*'))
                   and (lbl is None or f'"{lbl}"' in f.message) for r, g, lbl in rules)
    return ignored

def main(argv):
    if '--rules' in argv:
        for fn in FLOW_RULES + ESQL_RULES + [cross_rules]:
            rid = getattr(fn, 'rule_id', 'C-MODULE / C-COMPUTEMODE')
            sev = getattr(fn, 'severity', 'error/warn')
            print(f'{rid}  ({sev})\n    ' + ' '.join(fn.__doc__.split()) + '\n')
        return 0
    show_warn = '--no-warn' not in argv
    paths = [a for a in argv if not a.startswith('--')]
    if not paths:
        print(__doc__); return 2
    global TERMINALS
    TERMINALS = load_terminals()
    flow_files, esql_files = collect(paths)
    findings, flows, esqls = [], [], []
    for f in flow_files:
        try:
            flows.append(load_flow(f))
        except ET.ParseError as e:
            findings.append(Finding('F-XML', 'error', f, e.position[0], f'not well-formed XML: {e}'))
    for f in esql_files:
        esqls.append(load_esql(f))
    for flow in flows:
        for rule in FLOW_RULES:
            for x in rule(flow):
                findings.append(Finding(rule.rule_id, rule.severity, x.path, x.line, x.message))
    for ef in esqls:
        for rule in ESQL_RULES:
            for x in rule(ef):
                findings.append(Finding(rule.rule_id, rule.severity, x.path, x.line, x.message))
    findings += list(cross_rules(flows, esqls))
    ignored = load_ignores(paths)
    skipped = [f for f in findings if ignored(f)]
    findings = [f for f in findings if not ignored(f)]
    errors = [f for f in findings if f.severity == 'error']
    for f in sorted(findings, key=lambda f: (f.path, f.line)):
        if f.severity == 'error' or show_warn:
            print(f'{f.path}:{f.line}: {f.severity.upper()} [{f.rule}] {f.message}')
    note = '' if TERMINALS else ' (no ACE install found: terminal check skipped)'
    print(f'\nace-lint: {len(flows)} flows, {len(esqls)} ESQL files, '
          f'{len(errors)} errors, {len(findings) - len(errors)} warnings, {len(skipped)} ignored{note}', file=sys.stderr)
    return 1 if errors else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
