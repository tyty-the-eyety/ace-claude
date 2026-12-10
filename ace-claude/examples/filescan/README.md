# FileExists + FileIterator (runtime-proven on ACE 13.0.9.0)

Workspace proof: `FILE_SCAN_APP` / `FILE_SCAN_MF`. Standalone server, MQ `TEST_QM`, tested 2026-12-10.
Builds clean with `mqsicreatebar -cleanBuild`.

## What the nodes are

- **FileExists is an input node** (no `in` terminal). It polls `inputDirectory` every `waitInterval` seconds
  (default 5). It **never reads file content**: the message has only `Properties`, and the file metadata is in
  LocalEnvironment. Terminals: out, failure, catch.
- **FileIterator** (no properties) takes FileExists output and propagates **one message per file** on `out`, then one on
  `EOD`. Each `out` message sets `LocalEnvironment.Destination.File.Directory/Name`, which is exactly where **FileRead** looks
  by default. So `FileExists → FileIterator → FileRead` needs no ESQL.

| FileExists attribute | Default | Notes |
|---|---|---|
| `inputDirectory`, `filenamePattern` (`*`), `excludePattern`, `recursiveDirectories` | | same as FileInput |
| `listMode` | `false` | `false`: one message per file. `true`: one message carrying the whole list |
| `deleteFileAction` | `always` | `always`: ACE deletes each file after propagation. `never`: **your flow must move or delete it** (see blocking) |
| `waitInterval` | 5 | poll seconds |
| `transactionMode`, `retryMechanism`, FTP/SFTP group | | as FileInput |

## Trees

`listMode=false`: one message per file:
```
LocalEnvironment.File.{Directory, Name, LastModified, IsEmpty, TimeStamp, ProcessedBy, FromFTP}
LocalEnvironment.Wildcard.WildcardMatch
```
`listMode=true`: one message per poll:
```
LocalEnvironment.Files.{TimeStamp, ProcessedBy, FromFTP, TotalInList}
LocalEnvironment.Files.File[n].{Directory, Name, LastModified, IsEmpty, Wildcard.WildcardMatch}
```
FileIterator `out` (per file), in either mode:
```
LocalEnvironment.Destination.File.{Directory, Name, LastModified, IsEmpty, ProcessedBy, TimeStamp, NumberInList, TotalInList}
```
FileIterator `EOD` gets the original list back (`LocalEnvironment.Files...`) and is used for an end-of-batch summary.

## Results

| Path | Setup | Result |
|---|---|---|
| `exists_batch` | `listMode=true`, `deleteFileAction=never` → FileIterator → FileRead (`fileDispositionAction=delete`, BLOB) | a.csv "1 of 2" and b.csv "2 of 2" with content, then EOD `{"total":2,"names":["a.csv","b.csv"]}`. Files deleted by FileRead, `skip.txt` untouched |
| `exists_each` | defaults (`listMode=false`, `deleteFileAction=always`) | one `arrived` message per file, **no body**. A 0-byte file gives `IsEmpty=TRUE`. Files deleted |
| `exists_never` | `listMode=true`, `deleteFileAction=never`, nothing removes the file | first poll propagates, then **BIP9944S/BIP9934S: node blocked** (logged every poll) until the file is removed. It then picks up new files and blocks again |

## Rule

With `deleteFileAction=never`, something downstream (usually FileRead's `fileDispositionAction`) must remove or move
each file before the transaction ends. Otherwise the node blocks the whole directory.

## Smoke test

```bash
runmqsc TEST_QM < filescan_queues.mqsc
mkdir -p /tmp/fx/{batch,each,never}
printf 'id,v\n1,a\n' > /tmp/fx/batch/a.csv; printf 'id,v\n2,b\n' > /tmp/fx/batch/b.csv
printf 'id,v\n3,c\n' > /tmp/fx/each/c.csv; : > /tmp/fx/each/empty.csv
sleep 8; /opt/mqm/samp/bin/amqsget FILE.SCAN.OUT TEST_QM
```
