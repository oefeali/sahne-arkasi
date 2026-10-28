#!/bin/sh
# Oracle Cloud Ubuntu (22.04/24.04, ARM ya da AMD) sunucusunda BİR KEZ çalıştırılır: Docker, güvenlik duvarı, repo.
# Kullanım (sunucuda, ubuntu kullanıcısıyla):  sh kurulum.sh
set -eu
REPO=git@github.com:oefeali/sahne-arkasi.git
HEDEF=$HOME/sahne-arkasi

sudo apt-get update
sudo apt-get install -y docker.io docker-compose-v2 git iptables-persistent unattended-upgrades
sudo usermod -aG docker "$USER"

# Oracle imajları 22 dışındaki portları sunucu içinde de reddeder: 80/443 açılır (konsoldaki Security List ayrıca)
for kural in "tcp 80" "tcp 443" "udp 443"; do
    set -- $kural
    sudo iptables -C INPUT -p "$1" --dport "$2" -j ACCEPT 2>/dev/null \
        || sudo iptables -I INPUT 5 -p "$1" --dport "$2" -m state --state NEW -j ACCEPT
done
sudo netfilter-persistent save

# 2 GB'tan az bellek (AMD micro): Docker derlemesi için takas alanı
if [ "$(awk '/MemTotal/ {print $2}' /proc/meminfo)" -lt 2000000 ] && [ ! -f /swapfile ]; then
    sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
    echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
fi

# Repo özel: sunucuya yalnız okuma yetkili bir "deploy key"
ANAHTAR=$HOME/.ssh/sahne_deploy
if [ ! -f "$ANAHTAR" ]; then
    ssh-keygen -t ed25519 -N "" -C "oracle-sahne-arkasi" -f "$ANAHTAR"
    printf 'Host github.com\n  IdentityFile %s\n  IdentitiesOnly yes\n' "$ANAHTAR" >> "$HOME/.ssh/config"
fi
if [ ! -d "$HEDEF" ]; then
    echo
    echo "GitHub → oefeali/sahne-arkasi → Settings → Deploy keys → Add deploy key (Allow write access KAPALI):"
    cat "$ANAHTAR.pub"
    echo
    printf 'Ekledikten sonra Enter… ' && read -r _
    git clone "$REPO" "$HEDEF"
fi

# GitHub Actions yayını için ayrı anahtar: yalnızca guncelle.sh çalıştırabilir (zorunlu komut)
YAYIN=$HOME/.ssh/gha_yayin
if [ ! -f "$YAYIN" ]; then
    ssh-keygen -t ed25519 -N "" -C "github-actions-yayin" -f "$YAYIN"
    printf 'command="sh %s/deploy/oracle/guncelle.sh",no-port-forwarding,no-agent-forwarding,no-X11-forwarding,no-pty %s
'         "$HEDEF" "$(cat "$YAYIN.pub")" >> "$HOME/.ssh/authorized_keys"
    echo
    echo "GitHub → Settings → Secrets and variables → Actions → ORACLE_SSH_KEY olarak bu ÖZEL anahtarı ekleyin, sonra sunucudan silin:"
    echo "  cat $YAYIN   (kopyaladıktan sonra:  rm $YAYIN)"
fi

if [ ! -f "$HEDEF/deploy/oracle/.env" ]; then
    cp "$HEDEF/deploy/oracle/.env.example" "$HEDEF/deploy/oracle/.env"
    chmod 600 "$HEDEF/deploy/oracle/.env"
fi
echo
echo "Şimdi $HEDEF/deploy/oracle/.env dosyasını doldurun, sonra:  exit  (docker grubu için yeniden bağlanın)"
echo "ve tekrar bağlanıp:  sh $HEDEF/deploy/oracle/guncelle.sh"
