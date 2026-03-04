#!/bin/sh
echo "Кодогенерация"

datamodel-codegen \
  --input openapi/marketplace.yaml \
  --input-file-type openapi \
  --output generated/models.py \
  --output-model-type pydantic_v2.BaseModel \
  --use-annotated \
  --use-standard-collections \
  --field-constraints \
  --capitalise-enum-members \
  --use-double-quotes

sed -i 's/from pydantic import \(.*\)AwareDatetime, \(.*\)/from datetime import datetime\nfrom pydantic import \1\2/' generated/models.py
sed -i 's/from pydantic import \(.*\), AwareDatetime/from datetime import datetime\nfrom pydantic import \1/' generated/models.py
sed -i 's/AwareDatetime/datetime/g' generated/models.py

touch generated/__init__.py
echo "Готово: generated/models.py"