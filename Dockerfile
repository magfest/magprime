FROM ghcr.io/magfest/ubersystem:super2026
ENV uber_plugins=["magprime"]

# install plugins
COPY . plugins/magprime/

RUN $HOME/.local/bin/uv pip install --system -r requirements.txt;
