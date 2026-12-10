#!/usr/bin/env python3
"""Tests for ace-lint.py: one seeded mistake per rule, plus one clean flow that must pass.

  python3 test_ace_lint.py        # prints PASS/FAIL per case, exit 1 on any failure
"""
import os, re, subprocess, sys, tempfile, textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
LINT = os.path.join(HERE, 'ace-lint.py')

def flow(nodes, conns='', name='T_MF', extra_ns=()):
    """Build a minimal .msgflow. nodes: list of (id, type, label, attrs-string[, children])."""
    types = sorted({n[1] for n in nodes} | set(extra_ns))
    ns = ' '.join(f'xmlns:{t}.msgnode="{t}.msgnode"' for t in types)
    body = ''
    for n in nodes:
        nid, t, label, attrs = n[:4]
        kids = n[4] if len(n) > 4 else ''
        body += (f'<nodes xmi:type="{t}.msgnode:FCMComposite_1" xmi:id="FCMComposite_1_{nid}" {attrs}>'
                 f'<translation xmi:type="utility:ConstantString" string="{label}"/>{kids}</nodes>\n')
    return textwrap.dedent(f'''<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" xmlns:ecore="http://www.eclipse.org/emf/2002/Ecore"
 xmlns:eflow="http://www.ibm.com/wbi/2005/eflow" xmlns:utility="http://www.ibm.com/wbi/2005/eflow_utility" {ns}
 nsURI="{name}.msgflow" nsPrefix="{name}.msgflow">
<eClassifiers xmi:type="eflow:FCMComposite" name="FCMComposite_1"><composition>
{body}{conns}
</composition></eClassifiers></ecore:EPackage>
''')

def conn(i, src, st, dst, dt='in'):
    return (f'<connections xmi:type="eflow:FCMConnection" xmi:id="FCMConnection_{i}" sourceNode="FCMComposite_1_{src}" '
            f'sourceTerminalName="OutTerminal.{st}" targetNode="FCMComposite_1_{dst}" targetTerminalName="InTerminal.{dt}"/>')

ESQL_OK = '''CREATE COMPUTE MODULE T_MF_Ok
  CREATE FUNCTION Main() RETURNS BOOLEAN
  BEGIN
    SET OutputRoot = InputRoot;
    RETURN TRUE;
  END;
END MODULE;
'''

# (case name, expected rule or None for "must be clean", {filename: content})
CASES = [
    ('clean flow passes', None, {
        'T_MF.msgflow': flow([(1, 'ComIbmMQInput', 'IN.Q', 'queueName="IN.Q" messageDomainProperty="JSON"'),
                              (2, 'ComIbmCompute', 'copy_it', 'computeExpression="esql://routine/#T_MF_Ok.Main"'),
                              (3, 'ComIbmMQOutput', 'OUT.Q', 'queueName="OUT.Q"')],
                             conn(1, 1, 'out', 2) + conn(2, 2, 'out', 3)),
        'T_MF.esql': ESQL_OK}),
    ('missing xmlns', 'F-XMLNS', {
        'T_MF.msgflow': flow([(1, 'ComIbmMQInput', 'IN.Q', '')]).replace('xmlns:ComIbmMQInput.msgnode="ComIbmMQInput.msgnode"', '')}),
    ('duplicate label', 'F-DUPLABEL', {
        'T_MF.msgflow': flow([(1, 'ComIbmMQOutput', 'OUT.Q', ''), (2, 'ComIbmMQOutput', 'OUT.Q', '')])}),
    ('Validate has no out terminal', 'F-TERM', {
        'T_MF.msgflow': flow([(1, 'ComIbmValidate', 'check', 'domain="JSON"'), (2, 'ComIbmMQOutput', 'OUT.Q', '')],
                             conn(1, 1, 'out', 2))}),
    ('messageDomain instead of messageDomainProperty', 'F-DOMAIN', {
        'T_MF.msgflow': flow([(1, 'ComIbmMQInput', 'IN.Q', 'messageDomain="JSON"')])}),
    ('replyToQ without request', 'F-REPLYTOQ', {
        'T_MF.msgflow': flow([(1, 'ComIbmMQOutput', 'REQ.Q', 'queueName="REQ.Q" replyToQ="REPLY.Q"')])}),
    ('relative directory', 'F-RELPATH', {
        'T_MF.msgflow': flow([(1, 'ComIbmFileInput', 'files_in', 'inputDirectory="in"')])}),
    ('DataInsert node', 'F-DATANODE', {
        'T_MF.msgflow': flow([(1, 'ComIbmDataInsert', 'insert', 'dataSource="DSN"')])}),
    ('DatabaseInput expression with .Main', 'F-DBEXPR', {
        'T_MF.msgflow': flow([(1, 'ComIbmDatabaseInput', 'events', 'databaseInputExpression="esql://routine/#Ev.Main"')])}),
    ('RCD failure wired, default timing', 'F-RCD', {
        'T_MF.msgflow': flow([(1, 'ComIbmResetContentDescriptor', 'reparse', 'messageDomain="JSON"'),
                              (2, 'ComIbmMQOutput', 'BAD.Q', '')], conn(1, 1, 'failure', 2))}),
    ('Invoke without targetApplication', 'F-CALLABLE', {
        'T_MF.msgflow': flow([(1, 'ComIbmCallableFlowInvoke', 'call', 'targetEndpointName="pricing"')])}),
    ('FileExists never, nothing deletes', 'F-FILEEXISTS', {
        'T_MF.msgflow': flow([(1, 'ComIbmFileExists', 'scan', 'inputDirectory="/tmp/x" deleteFileAction="never"'),
                              (2, 'ComIbmFileIterator', 'each', ''), (3, 'ComIbmFileRead', 'read', '')],
                             conn(1, 1, 'out', 2) + conn(2, 2, 'out', 3))}),
    ('Log4j with $Root placeholder', 'F-LOG', {
        'T_MF.msgflow': flow([(1, 'ComIbmLog4j', 'log', 'logText="sku=$Root.JSON.Data.sku$"')])}),
    ('variable named out', 'E-RESERVED', {
        'T.esql': ESQL_OK.replace('SET OutputRoot = InputRoot;', 'DECLARE out REFERENCE TO OutputRoot;')}),
    ('RANDOM()', 'E-NOTESQL', {
        'T.esql': ESQL_OK.replace('SET OutputRoot = InputRoot;', 'DECLARE r FLOAT RANDOM();')}),
    ('[LAST]', 'E-LAST', {
        'T.esql': ESQL_OK.replace('SET OutputRoot = InputRoot;', 'SET OutputRoot = InputRoot.*[LAST];')}),
    ('hh in format', 'E-HH', {
        'T.esql': ESQL_OK.replace('SET OutputRoot = InputRoot;', "DECLARE t CHARACTER CAST(CURRENT_TIMESTAMP AS CHARACTER FORMAT 'yyyy-MM-dd hh:mm');")}),
    ('PROPAGATE without RETURN FALSE', 'E-PROPAGATE', {
        'T.esql': ESQL_OK.replace('SET OutputRoot = InputRoot;', 'PROPAGATE;')}),
    ('FILTER module uses InputRoot', 'E-MODROOT', {
        'T.esql': 'CREATE FILTER MODULE F\n CREATE FUNCTION Main() RETURNS BOOLEAN\n BEGIN\n RETURN InputRoot.JSON.Data.x = 1;\n END;\nEND MODULE;\n'}),
    ('DATABASEEVENT missing procedures and Key', 'E-DBEVENT', {
        'T.esql': 'CREATE DATABASEEVENT MODULE Ev\n CREATE PROCEDURE ReadEvents(IN NewEvents REFERENCE)\n BEGIN\n SET NewEvents.Event[1].Usr.Id = 1;\n END;\nEND MODULE;\n'}),
    ('computeMode missing for LocalEnvironment write', 'C-COMPUTEMODE', {
        'T_MF.msgflow': flow([(1, 'ComIbmCompute', 'set_status', 'computeExpression="esql://routine/#T_MF_Ok.Main"')]),
        'T_MF.esql': ESQL_OK.replace('RETURN TRUE;', 'SET OutputLocalEnvironment.Destination.HTTP.ReplyStatusCode = 202;\n RETURN TRUE;')}),
    ('ESQL module not found', 'C-MODULE', {
        'T_MF.msgflow': flow([(1, 'ComIbmCompute', 'x', 'computeExpression="esql://routine/#Nope.Main"')])}),
]

def main():
    failed = 0
    for name, rule, files in CASES:
        with tempfile.TemporaryDirectory() as d:
            for fn, content in files.items():
                open(os.path.join(d, fn), 'w').write(content)
            r = subprocess.run([sys.executable, LINT, d], capture_output=True, text=True)
            rules_hit = set(re.findall(r'(?:ERROR|WARN) \[([A-Z]-[A-Z]+)\]', r.stdout))
            ok = (not rules_hit) if rule is None else (rule in rules_hit)
            failed += not ok
            print(f'{"PASS" if ok else "FAIL"}  {name:48} expected {rule or "no findings"}; got {sorted(rules_hit) or "none"}')
    print(f'\n{len(CASES) - failed}/{len(CASES)} passed')
    return 1 if failed else 0

if __name__ == '__main__':
    sys.exit(main())
