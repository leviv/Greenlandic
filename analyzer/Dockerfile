# Greenlandic morphological analysis (GiellaLT lang-kal, GPL-3.0) from Apertium's nightly packages.
FROM --platform=linux/amd64 debian:sid-slim
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 DEBIAN_FRONTEND=noninteractive
RUN apt-get -qy update && apt-get -qy install --no-install-recommends ca-certificates curl gnupg python3 && \
    curl -fsSL https://apertium.projectjj.com/apt/apertium-packaging.public.gpg -o /etc/apt/trusted.gpg.d/apertium.gpg && \
    curl -fsSL https://apertium.projectjj.com/apt/apertium.pref -o /etc/apt/preferences.d/apertium.pref && \
    chmod 644 /etc/apt/trusted.gpg.d/apertium.gpg /etc/apt/preferences.d/apertium.pref && \
    echo "deb http://apertium.projectjj.com/apt/nightly sid main" > /etc/apt/sources.list.d/apertium.list && \
    apt-get -qy update && apt-get -qy install --no-install-recommends cg3 hfst giella-kal && \
    rm -rf /var/lib/apt/lists/*
COPY analyse.sh server.py /app/
RUN chmod +x /app/analyse.sh && useradd -r analyzer
USER analyzer
ENV PORT=8080
EXPOSE 8080
CMD ["python3", "/app/server.py"]
