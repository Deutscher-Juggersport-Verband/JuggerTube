ssl_protocols TLSv1.2 TLSv1.3;
ssl_prefer_server_ciphers off;
ssl_session_cache shared:SSL:10m;
ssl_session_timeout 1d;
add_header Strict-Transport-Security "max-age=31536000" always;
# Profilbilder max. 2 MB plus Multipart-Overhead (wie im nginx der Umgebung)
client_max_body_size 3m;
