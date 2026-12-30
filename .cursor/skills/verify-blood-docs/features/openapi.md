# OpenAPI Model

Load an OpenAPI 3.0 or 3.1 description, in JSON or YAML, into one typed model for building API reference pages. This is a Blood API with no `blood-docs` command yet. The journey drives a small release program over real files.

## Sub-features

- One `ApiSpec` for both versions and both formats: info, servers, tags, paths, operations, parameters, headers, request bodies, responses, examples, security schemes, webhooks and schemas.
- Schemas named by `SchemaId`, so a schema that contains itself is a repeated ID.
- `$ref` within a file and to other local files. In 3.1, keywords beside a `$ref` count.
- A list of every local file used, including files that were not found.
- `BD_OAS_*` diagnostics with file, line and column. Fields the model does not interpret are kept as JSON in `extras` and reported.
- Fixed limits on size, depth, YAML aliases, files and output. A caller can lower them but not raise them.

## How to get to it (user POV)

Call `bdocs.openapi.load(path, text, format, find_file)`. `find_file` takes a path such as `api/common.yaml` and returns that file's text or `.None`. The package itself reads no files and never passes a URL to `find_file`. A `find_file` that reads a disk must resolve symbolic links and return `.None` for a file outside the description's folder, as the [driver](../fixtures/openapi.blood) does.

Read `result.spec`, `result.dependencies` and `result.diagnostics`. `spec` is `.None` when the first file is unreadable, its version is unsupported or a limit was reached. Other errors leave out only the part they describe, so also check `result.has_errors()`. Look up IDs with `spec.schema(id)`, `spec.parameter(id)`, `spec.header(id)`, `spec.request_body(id)` and `spec.response(id)`. `spec.find_operation("GET /users/{id}")` accepts the `METHOD /path` form of `openapi` in page frontmatter.

## Driving it with verify-blood-docs.sh

After launch and doctor, run this block from the repository root. It builds the [driver](../fixtures/openapi.blood) in a disposable workspace and downloads two public descriptions, about 60 MB in total. Both are MIT licensed and pinned by commit and checksum: [GitHub's REST API](https://github.com/github/rest-api-description) and [Stripe's API](https://github.com/stripe/openapi).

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
# Drop the packages that only other members use. What stays must be pinned as in the repository.
(cd "$stage" && "${BLOOD_BIN:-blood}" pkg lock)
if grep -Fxvf package.lock "$stage/package.lock"; then echo "the lock changed" >&2; exit 1; fi
(cd "$stage" && "${BLOOD_BIN:-blood}" build bdocs.oas_driver.main --release -o ./openapi-driver)
mv "$stage/openapi-driver" "$SCRATCH/bin/"
cp pkg/openapi/fixtures/* "$SCRATCH/"
has() { grep -Fxq -- "$2" "$EV/$1.stdout" || { echo "missing in $1: $2" >&2; exit 1; }; }

# The same model from both formats, for 3.0 and 3.1.
for name in commerce-3.0 events-3.1; do
  "$SCRIPT" drive "openapi-same-$name" -- openapi-driver same "$name.json" "$name.yaml"
done
"$SCRIPT" drive openapi-commerce -- openapi-driver report commerce-3.0.yaml --all
has openapi-commerce 'errors 0 warnings 0'
has openapi-commerce 'paths 40 operations 100 webhooks 0 servers 2 tags 20'
"$SCRIPT" drive openapi-events -- openapi-driver report events-3.1.yaml --all
has openapi-events 'warning[BD_OAS_UNSUPPORTED] events-3.1.yaml:84:7: `callbacks` is not modeled and is kept as JSON'
mkdir -p "$SCRATCH/api/parts" "$SCRATCH/outside"
cat > "$SCRATCH/api/tree.yaml" <<'YAML'
openapi: 3.1.0
info: {title: Tree, version: "1"}
paths: {}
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
{"openapi": "3.1.0", "info": {"title": "Tree", "version": "1"}, "paths": {}, "components": {"schemas": {"Node": {
  "type": ["object", "null"], "required": ["id"],
  "properties": {"id": {"type": "integer", "minimum": 1},
    "next": {"$ref": "#/components/schemas/Node", "description": "May be null"}},
  "if": {"required": ["next"]}}}}}
JSON
"$SCRIPT" drive openapi-same -- openapi-driver same api/tree.json api/tree.yaml
"$SCRIPT" drive openapi-tree -- openapi-driver report api/tree.yaml --all
has openapi-tree 'errors 0 warnings 1'
has openapi-tree 'warning[BD_OAS_UNSUPPORTED] api/tree.yaml:12:7: `if` is not modeled and is kept as JSON'
has openapi-tree 'schemas 3 named 1 properties 2 schema-extras 1'

# Files, dependencies and located errors. A link that leads outside the folder is not read.
cat > "$SCRATCH/api/root.yaml" <<'YAML'
openapi: 3.1.0
info: {title: Split, version: "1"}
paths: {}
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
for at in FILE_MISSING:7:12 REF_REMOTE:8:11 REF_OUTSIDE:9:10 FILE_MISSING:10:12 FILE_MISSING:11:11; do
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
cat > "$SCRATCH/api/operations.yaml" <<'YAML'
openapi: 3.1.1
info: {title: Broken operations, version: "1"}
paths:
  /pets/{id}: {$ref: "#/components/pathItems/Shared"}
  /pets/{petId}: {$ref: "#/components/pathItems/Shared"}
  /a: {$ref: "#/paths/~1b", get: {security: none}}
  /b: {$ref: "#/paths/~1a"}
components:
  pathItems:
    Shared:
      get: {operationId: getPet, responses: {200: {$ref: "#/components/responses/Pet", description: One pet}}}
  responses:
    Pet:
      description: Pet
      headers:
        Next: {content: {a/b: {encoding: {x: {headers: {Next: {$ref: "#/components/responses/Pet/headers/Next", description: Again}}}}}}}
YAML
"$SCRIPT" drive --expect-exit 1 openapi-operations -- openapi-driver report api/operations.yaml --all
grep -Fq "warning[BD_OAS_DUPLICATE_PATH] api/operations.yaml:5:3:" "$EV/openapi-operations.stdout"
for at in TYPE:6:35 REF_CYCLE:6:8 REF_CYCLE:7:8 DUPLICATE_OPERATION:11:13; do
  grep -Fq "error[BD_OAS_${at%%:*}] api/operations.yaml:${at#*:}:" "$EV/openapi-operations.stdout"
done
has openapi-operations 'errors 4 warnings 1'

# Public descriptions.
GH=https://raw.githubusercontent.com/github/rest-api-description/969698b2f8d0d511d3ed208a3868d0772d4f5df6
ST=https://raw.githubusercontent.com/stripe/openapi/2b75040c793dde22a3382eed6054a4bdbcf6e028/openapi
mkdir -p "$SCRATCH/public"
printf '%s\n' \
  github-3.0.json "$GH/descriptions/api.github.com/api.github.com.2022-11-28.json" \
  github-3.1.json "$GH/descriptions-next/api.github.com/api.github.com.2022-11-28.json" \
  github-3.1.yaml "$GH/descriptions-next/api.github.com/api.github.com.2022-11-28.yaml" \
  stripe.json "$ST/spec3.json" \
  stripe.yaml "$ST/spec3.yaml" |
  (cd "$SCRATCH/public" && xargs -P 5 -n 2 curl -sfL --retry 3 -o)
(cd "$SCRATCH/public" && sha256sum -c - <<'SUMS'
cd5e8999815ddd9e98e711615dce3003cf3a2bf1fda851f11e607829c42fe809  github-3.0.json
e40664a65aa7117d894e1a68c673fa8f13f56beafee6cc9d7f0e9e4c2bb2c340  github-3.1.json
bfe6d7574571cfab0a737f0484da857c80b487b2ca2d8a4ed0c463fea7bbe18a  github-3.1.yaml
7cff4cc46d0654101a36a3302f7544640f5f73e4f3cad6f264f0e23c19fa1776  stripe.json
585b581504ae0d6760b823cdfae4ac8a218b53f2c32c0135f6a4e35a84d874f6  stripe.yaml
SUMS
)
"$SCRIPT" drive openapi-github30 -- openapi-driver report public/github-3.0.json
has openapi-github30 'errors 0 warnings 151'
has openapi-github30 'paths 858 operations 1307 webhooks 0 servers 1 tags 48'
has openapi-github30 'schemas 44339 named 1027 properties 41970 schema-extras 154'
"$SCRIPT" drive openapi-github31 -- openapi-driver report public/github-3.1.json
has openapi-github31 'errors 0 warnings 4'
has openapi-github31 'finding 2 warning BD_OAS_UNSUPPORTED nullable'
has openapi-github31 'paths 858 operations 1307 webhooks 278 servers 1 tags 48'
has openapi-github31 'schemas 46003 named 1006 properties 41248 schema-extras 7'
"$SCRIPT" drive openapi-stripe -- openapi-driver report public/stripe.json
has openapi-stripe 'errors 0 warnings 633'
has openapi-stripe 'paths 431 operations 612 webhooks 0 servers 1 tags 0'
has openapi-stripe 'schemas 25819 named 1538 properties 18825 schema-extras 3384'
"$SCRIPT" drive openapi-same-stripe -- openapi-driver same public/stripe.json public/stripe.yaml
# GitHub's YAML leaves four strings unquoted that its JSON quotes.
sed -E "s/^( *percentile: )0\.16001e0$/\1'0.16001e0'/" "$SCRATCH/public/github-3.1.yaml" > "$SCRATCH/public/github-quoted.yaml"
"$SCRIPT" drive openapi-same-github -- openapi-driver same public/github-3.1.json public/github-quoted.yaml

# At most 15 ms median for 100 operations.
for format in json yaml; do
  "$SCRIPT" drive "openapi-bench-$format" -- openapi-driver bench "commerce-3.0.$format" 200
  median=$(sed -n 's/.* median_us=\([0-9]*\).*/\1/p' "$EV/openapi-bench-$format.stdout")
  test "$median" -le 15000
done
)
```

## Gotchas

- Files are read as `.json` or as YAML by extension. Other names count as JSON when they start with `{` or `[`.
- Remote references, `$anchor` names and absolute paths are errors. So is a path that leaves the first file's directory.
- Two schemas can share an ID. A component that is only a `$ref` has its target's ID, and the target keeps its own name.
- `reference` is set only in 3.1, for a `$ref` with other keywords beside it. Show both. In 3.0 those keywords are ignored, with a warning.
- A discriminator `mapping` value is a schema name in the first file. It is a file reference only if it contains `/` or `#`, or ends in `.json`, `.yaml` or `.yml`. Write `./name` for any other file.
- File names that differ only in letter case are separate files, even on a disk that ignores case. `Pet.json` and `pet.json` are two dependencies there, and their schemas get different IDs.
- Only the 32 MB file size is a limit for each file. Files, values, YAML aliases, output and diagnostics are counted over the whole load.
- One message at one place is reported and counted once, however many references lead to it.
- A message shows at most 200 bytes of each name, and `…` where it was cut. The position is always exact.
- `BD_OAS_CONFLICT` marks two fields that OpenAPI does not allow together. The model keeps both. Only `schema` with `content` is an error. The others can both be shown, so they are warnings.
- A server variable whose `enum` is empty or lacks the `default` is an error in 3.1 and a warning in 3.0, where the specification says SHOULD.
- A `security` value that cannot be read becomes a requirement for one scheme with an empty name. It never becomes an empty list, which would mean that no authentication is needed.
- Operations are compared after references and replacements, so two paths that share a path item with an `operationId` are a `BD_OAS_DUPLICATE_OPERATION`.
- Two paths that differ only in parameter names are a `BD_OAS_DUPLICATE_PATH` warning. OpenAPI forbids them, but public descriptions such as GitHub's have them.
- References that only lead back to themselves are an error at every member of the loop. Path items in a loop each keep only their own fields.
- A chain of references can have any length. The order of keys in a file does not change what a reference leads to or what is reported about it.
- A description beside a reference makes a separate copy with its own ID. Every use of that reference shares the copy.
- In 3.0, `nullable` without `type` has no effect. It is kept in `extras` with a `BD_OAS_VALUE` warning, which accounts for every Stripe warning and all but two of GitHub 3.0's.
- `callbacks`, `links`, `if`, `patternProperties`, `unevaluatedProperties` and similar are kept as JSON. References inside them are not followed, so files used only there are not dependencies.
- Numbers keep their spelling. `1.50` and `1.5` are different text in the model, and different keys in an object.
- A dependency with `found: false` still matters to a build cache, because creating that file changes the result.
- `peak_rss` in the benchmark is `unknown` outside Linux.
