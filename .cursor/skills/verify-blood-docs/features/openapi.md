# OpenAPI Model

Load the schemas of an OpenAPI 3.0 or 3.1 description, in JSON or YAML, into one typed model for building API reference pages. This is a Blood API with no `blood-docs` command yet. The journey drives a small release program over real files.

## Sub-features

- One `ApiSpec` for both versions and both formats. It has the description's info and schemas. Operations, parameters and the rest are kept as JSON and reported until the model covers them.
- Schemas named by `SchemaId`, so a schema that contains itself is a repeated ID.
- `$ref` within a file and to other local files. In 3.1, keywords beside a `$ref` count.
- A list of every local file used, including files that were not found.
- `BD_OAS_*` diagnostics with file, line and column. Fields the model does not interpret are kept as JSON in `extras` and reported.
- Fixed limits on size, depth, YAML aliases, files and output. A caller can lower them but not raise them.

## How to get to it (user POV)

Call `bdocs.openapi.load(path, text, format, find_file)`. `find_file` takes a path such as `api/common.yaml` and returns that file's text or `.None`. The package itself reads no files and never passes a URL to `find_file`. A `find_file` that reads a disk must resolve symbolic links and return `.None` for a file outside the description's folder, as the [driver](../fixtures/openapi.blood) does.

Read `result.spec`, `result.dependencies` and `result.diagnostics`. `spec` is `.None` when the first file is unreadable, its version is unsupported or a limit was reached. Other errors leave out only the part they describe, so also check `result.has_errors()`. Look up IDs with `spec.schema(id)`.

## Driving it with verify-blood-docs.sh

After launch and doctor, run this block from the repository root. It builds the [driver](../fixtures/openapi.blood) in a disposable workspace.

```sh
(
set -eu
SCRIPT=.cursor/skills/verify-blood-docs/scripts/verify-blood-docs.sh
SCRATCH="/tmp/blood-docs-verify-scratch-${RUN_ID}"
EV="/tmp/blood-docs-verify-evidence-${RUN_ID}"
stage=$(mktemp -d "$PWD/.verify-stage.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/pkg/driver/src"
cp package.lock "$stage/"
cp -R pkg/core pkg/openapi "$stage/pkg/"
cp .cursor/skills/verify-blood-docs/fixtures/openapi.blood "$stage/pkg/driver/src/"
cat > "$stage/workspace.blood" <<'BLOOD'
Workspace { members: ["pkg/core", "pkg/openapi", "pkg/driver"], toolchain: "0.0.23" }
BLOOD
cat > "$stage/pkg/driver/package.blood" <<'BLOOD'
Package {
    name: "bdocs.oas_driver"
    src: "src"
    entry: "bdocs.oas_driver.main"
    caps: [.Env, .Fs, .Stdio]
    deps: [
        Dep { name: "bdocs.core", source: .Path { path: "../core" }, caps: [] }
        Dep { name: "bdocs.openapi", source: .Path { path: "../openapi" }, caps: [] }
    ]
}
BLOOD
(cd "$stage" && "${BLOOD_BIN:-blood}" build bdocs.oas_driver.main --release -o ./openapi-driver)
mv "$stage/openapi-driver" "$SCRATCH/bin/"
has() { grep -Fxq -- "$2" "$EV/$1.stdout" || { echo "missing in $1: $2" >&2; exit 1; }; }

# The same model from both formats.
mkdir -p "$SCRATCH/api/parts" "$SCRATCH/outside"
cat > "$SCRATCH/api/tree.yaml" <<'YAML'
openapi: 3.1.0
info: {title: Tree, version: "1"}
components:
  schemas:
    Node:
      type: [object, "null"]
      required: [id]
      properties:
        id: {type: integer, minimum: 1}
        next: {$ref: "#/components/schemas/Node", description: May be null}
      if: {required: [next]}
YAML
cat > "$SCRATCH/api/tree.json" <<'JSON'
{"openapi": "3.1.0", "info": {"title": "Tree", "version": "1"}, "components": {"schemas": {"Node": {
  "type": ["object", "null"], "required": ["id"],
  "properties": {"id": {"type": "integer", "minimum": 1},
    "next": {"$ref": "#/components/schemas/Node", "description": "May be null"}},
  "if": {"required": ["next"]}}}}}
JSON
"$SCRIPT" drive openapi-same -- openapi-driver same api/tree.json api/tree.yaml
"$SCRIPT" drive openapi-tree -- openapi-driver report api/tree.yaml --all
has openapi-tree 'errors 0 warnings 1'
has openapi-tree 'warning[BD_OAS_UNSUPPORTED] api/tree.yaml:11:7: `if` is not modeled and is kept as JSON'
has openapi-tree 'schemas 3 named 1 properties 2 schema-extras 1'

# Files, dependencies and located errors. A link that leads outside the folder is not read.
cat > "$SCRATCH/api/root.yaml" <<'YAML'
openapi: 3.1.0
info: {title: Split, version: "1"}
components:
  schemas:
    Pet: {$ref: parts/pet.json}
    Lost: {$ref: parts/lost.yaml}
    Far: {$ref: "https://example.com/far.yaml"}
    Up: {$ref: ../outside/secret.yaml}
    Link: {$ref: parts/link.yaml}
    Dir: {$ref: parts/dir/secret.yaml}
    Near: {$ref: parts/near.json}
YAML
echo '{"properties":{"self":{"$ref":"../root.yaml#/components/schemas/Pet"}}}' > "$SCRATCH/api/parts/pet.json"
echo 'title: secret' > "$SCRATCH/outside/secret.yaml"
ln -s ../../outside/secret.yaml "$SCRATCH/api/parts/link.yaml"
ln -s ../../outside "$SCRATCH/api/parts/dir"
ln -s pet.json "$SCRATCH/api/parts/near.json"
"$SCRIPT" drive --expect-exit 1 openapi-files -- openapi-driver report api/root.yaml --all
has openapi-files 'dependency api/parts/pet.json found=true'
has openapi-files 'dependency api/parts/near.json found=true'
for name in lost link dir/secret; do has openapi-files "dependency api/parts/$name.yaml found=false"; done
has openapi-files 'errors 5 warnings 0'
for at in FILE_MISSING:6:12 REF_REMOTE:7:11 REF_OUTSIDE:8:10 FILE_MISSING:9:12 FILE_MISSING:10:11; do
  grep -Fq "error[BD_OAS_${at%%:*}] api/root.yaml:${at#*:}:" "$EV/openapi-files.stdout"
done
if grep -q secret.*found=true "$EV/openapi-files.stdout"; then exit 1; fi

# Broken values are errors at their own place. A misspelled mapping name is not a file.
cat > "$SCRATCH/api/broken.yaml" <<'YAML'
openapi: 3.0.4
info: {title: Broken, version: "1"}
paths: {}
components:
  schemas:
    Number: {$ref: 123}
    Pet:
      discriminator: {propertyName: kind, mapping: {dog: Dgo}}
      multipleOf: 0
      minLength: 5.00
      allOf:
        -
        # ----- a comment, not a list item -----
        - {type: string}
YAML
"$SCRIPT" drive --expect-exit 1 openapi-broken -- openapi-driver report api/broken.yaml --all
for at in TYPE:6:14 REF_MISSING:8:53 VALUE:9:7 TYPE:12:9; do
  grep -Fq "error[BD_OAS_${at%%:*}] api/broken.yaml:${at#*:}:" "$EV/openapi-broken.stdout"
done
grep -Fq 'errors 4 ' "$EV/openapi-broken.stdout"
test "$(grep -c '^dependency' "$EV/openapi-broken.stdout")" -eq 1
)
```

## Gotchas

- Files are read as `.json` or as YAML by extension. Other names count as JSON when they start with `{` or `[`.
- Remote references, `$anchor` names and absolute paths are errors. So is a path that leaves the first file's directory.
- Two schemas can share an ID. A component that is only a `$ref` has its target's ID, and the target keeps its own name.
- `reference` is set only in 3.1, for a `$ref` with other keywords beside it. Show both. In 3.0 those keywords are ignored, with a warning.
- A discriminator `mapping` value is a schema name in the first file. It is a file reference only if it contains `/` or `#`, or ends in `.json`, `.yaml` or `.yml`. Write `./name` for any other file.
- File names that differ only in letter case are separate files, even on a disk that ignores case. `Pet.json` and `pet.json` are two dependencies there, and their schemas get different IDs.
- One message at one place is reported and counted once, however many references lead to it.
- `BD_OAS_CONFLICT` marks two fields that OpenAPI does not allow together. The model keeps both.
- In 3.0, `nullable` without `type` has no effect. It is kept in `extras` with a `BD_OAS_VALUE` warning.
- `if`, `patternProperties`, `unevaluatedProperties` and similar are kept as JSON. References inside them are not followed, so files used only there are not dependencies.
- Numbers keep their spelling. `1.50` and `1.5` are different text in the model, and different keys in an object.
- A dependency with `found: false` still matters to a build cache, because creating that file changes the result.
