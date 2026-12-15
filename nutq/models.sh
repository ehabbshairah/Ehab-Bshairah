#!/bin/bash
# Download / update the nutq pronunciation engine and its models. Safe to run again (updates in place).
#   bash nutq/models.sh          install what is missing
#   bash nutq/models.sh --update re-download the latest versions
set -e
UPD=0; [ "$1" = "--update" ] && UPD=1
export CAMELTOOLS_DATA=/opt/camel/data
if [ ! -x /opt/camel/bin/python3 ] || [ $UPD = 1 ]; then
  python3 -m venv /opt/camel
  /opt/camel/bin/pip install -q -U camel-tools mishkal onnxruntime tqdm huggingface_hub
  /opt/camel/bin/pip install -q -U --no-deps catt-tashkeel
fi
mkdir -p /opt/camel/data
for p in morphology-db-msa-r13 disambig-bert-unfactored-msa; do
  /opt/camel/bin/camel_data -i $( [ $UPD = 1 ] && echo -f ) $p >/dev/null 2>&1 || /opt/camel/bin/camel_data -i $p >/dev/null 2>&1 || true
done
# phoneme recognizer used by nutq/listen.py to check pronunciation (1.2 GB, Hugging Face)
if [ ! -f /opt/models/w2v-phoneme/pytorch_model.bin ] || [ $UPD = 1 ]; then
  SSL_CERT_FILE=/root/.ccr/ca-bundle.crt /opt/camel/bin/python3 -c "from huggingface_hub import snapshot_download as s; s('facebook/wav2vec2-xlsr-53-espeak-cv-ft', allow_patterns=['*.json','pytorch_model.bin'], local_dir='/opt/models/w2v-phoneme')" >/dev/null
fi
echo "nutq ready"
