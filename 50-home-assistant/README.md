# Painel de parede: Armbian + Home Assistant + kiosk na tela touch de 7"

Este diretório transforma a Pine A64+ com o kit de LCD touch de 7" em um painel
de parede com Home Assistant. Ele substitui, para esse uso, a imagem Buildroot
de `40-buildroot` (kernel 6.6.48), que continua no repositório como material de
estudo.

> **Estado: não testado em hardware.** Os scripts foram escritos e revisados,
> mas ainda não rodaram em uma placa real. A parte de maior risco é a imagem
> no LCD (veja [Riscos conhecidos](#riscos-conhecidos)).

## Por que Armbian

Situação em dezembro de 2026:

| Opção | Kernel | Serve? |
| --- | --- | --- |
| **Armbian (Debian 13 "trixie", minimal)** | 6.18 LTS (`current`) | **Recomendado.** Imagem pronta para a Pine A64/A64+, atualizações por `apt`, overlay do LCD de 7" já incluído. |
| Home Assistant OS | n/a | Não existe imagem para a Pine A64. |
| Home Assistant Supervised / Core | n/a | Métodos descontinuados pelo projeto desde a versão 2025.12. |
| Buildroot deste repo | 6.6.48 | Bom para aprender, mas sem gerenciador de pacotes, Docker ou navegador. |

O Armbian classifica a placa como "community supported": as imagens são
geradas automaticamente, sem garantia de teste a cada versão.

O Home Assistant roda como **Home Assistant Container** (Docker), que é o
método suportado em Linux genérico aarch64. A diferença para o HA OS é que
não há loja de add-ons: cada serviço extra (Mosquitto, Music Assistant,
go2rtc...) vira outro container.

## O que você precisa

- Pine A64+ (de preferência a de **2 GB**; com 1 GB o navegador e o Home
  Assistant juntos não cabem com folga)
- Kit de LCD touch de 7" da Pine64 (painel DSI Feiyang FY07024DI26A30-D e
  touch Goodix GT911)
- Cartão microSD de 16 GB ou mais, classe A1
- Fonte de 5 V / 2 A ou mais (o backlight puxa corrente; fonte fraca causa
  reinícios aleatórios)
- Cabo de rede e, para depurar, um adaptador serial (115200 8N1)

## 1. Gravar o Armbian

1. Baixe a imagem **Debian 13 (trixie) Minimal** em
   <https://www.armbian.com/pine64/> e confira o SHA.
2. Grave no cartão (troque `/dev/sdX`):

   ```bash
   xz -dc Armbian_*_Pine64_trixie_current_*_minimal.img.xz | sudo dd of=/dev/sdX bs=4M conv=fsync status=progress
   ```

3. Ligue a placa com cabo de rede. No primeiro login (`root` / `1234`, por
   serial ou SSH) o Armbian pede nova senha e cria um usuário.
4. Atualize e confira o kernel:

   ```bash
   sudo apt update && sudo apt full-upgrade -y
   uname -r        # esperado: 6.18.x-current-sunxi64
   ```

## 2. Copiar este diretório para a placa

```bash
sudo apt install -y git
git clone https://github.com/HBeserra/pine64.git
cd pine64/50-home-assistant/scripts
```

## Device tree usado

| Camada | Arquivo | Origem |
| --- | --- | --- |
| Base | `allwinner/sun50i-a64-pine64-plus.dtb` | Kernel mainline. É o DTB que o U-Boot `pine64_plus_defconfig` do Armbian carrega sozinho; vale para as placas de 1 GB e 2 GB (a RAM é detectada no boot). |
| Tela + touch | `overlay/sun50i-a64-pine64-7inch-lcd.dtbo` | Overlay do Armbian. Liga DSI, D-PHY, painel Feiyang, backlight por PWM e o touch GT911 no I2C0. |

Não é preciso trocar o DTB base nem usar o `.dts` customizado de
`40-buildroot`. Para conferir na placa:

```bash
cat /proc/device-tree/model        # Pine64+
ls /boot/dtb/allwinner/sun50i-a64-pine64-plus.dtb
ls /boot/dtb/allwinner/overlay/sun50i-a64-pine64-7inch-lcd.dtbo
```

## 3. Ligar o LCD e o touch

```bash
sudo ./10-enable-lcd.sh
sudo reboot
```

O script acrescenta `overlays=pine64-7inch-lcd` em `/boot/armbianEnv.txt`
(e guarda uma cópia em `armbianEnv.txt.bak`). Depois do reboot:

```bash
dmesg | grep -Ei 'dsi|feiyang|goodix'
ls /sys/class/backlight/          # deve listar "backlight"
cat /sys/class/drm/card*-DSI-1/status   # deve dizer "connected"
```

Brilho (0 a 8):

```bash
echo 6 | sudo tee /sys/class/backlight/backlight/brightness
```

### Plano B: compilar o overlay à mão

Se a imagem não trouxer `sun50i-a64-pine64-7inch-lcd.dtbo`, use a cópia em
[`overlay/`](overlay/sun50i-a64-pine64-7inch-lcd.dtso) (a mesma do Armbian
para o kernel 6.18):

```bash
sudo apt install -y device-tree-compiler cpp linux-headers-current-sunxi64
cd ../overlay
cpp -nostdinc -undef -x assembler-with-cpp \
    -I /usr/src/linux-headers-$(uname -r)/include \
    sun50i-a64-pine64-7inch-lcd.dtso \
  | dtc -@ -I dts -O dtb -o sun50i-a64-pine64-7inch-lcd.dtbo -
sudo mkdir -p /boot/overlay-user
sudo cp sun50i-a64-pine64-7inch-lcd.dtbo /boot/overlay-user/
echo 'user_overlays=sun50i-a64-pine64-7inch-lcd' | sudo tee -a /boot/armbianEnv.txt
sudo reboot
```

## 4. Instalar o Home Assistant

```bash
sudo ./20-install-home-assistant.sh
```

Instala Docker, ativa swap comprimido (zram) e sobe o container
`homeassistant` com a configuração em `/opt/homeassistant/config`. O primeiro
início leva alguns minutos. Abra `http://IP-DA-PLACA:8123` em outro
computador e crie a conta.

Variáveis opcionais: `TZ_NAME` (padrão `America/Sao_Paulo`), `HA_CONFIG`,
`HA_IMAGE`.

Para atualizar o Home Assistant depois, rode o mesmo script de novo: ele
baixa a imagem nova e recria o container, mantendo a configuração.

## 5. Instalar o kiosk

```bash
sudo ./30-install-kiosk.sh
sudo systemctl start ha-kiosk
```

Cria o usuário `kiosk` e o serviço `ha-kiosk`, que roda o
[cage](https://github.com/cage-kiosk/cage) (compositor Wayland de uma janela
só) com o Chromium em tela cheia no `tty1`. O navegador espera o Home
Assistant responder antes de abrir.

- Outra URL (por exemplo um dashboard específico):
  `sudo KIOSK_URL=http://localhost:8123/lovelace/quarto ./30-install-kiosk.sh`
- Faça login uma vez na tela touch; a sessão fica salva no perfil do usuário
  `kiosk`. Para não precisar de login, veja "trusted networks" na
  documentação do Home Assistant.
- Logs: `journalctl -u ha-kiosk -f`
- Teclado virtual: o cage não tem; no dia a dia o dashboard só precisa de
  toques.

## Riscos conhecidos

- **Imagem em branco no LCD.** Há relatos de 2025 (kernel 6.12, DietPi, que
  usa o kernel do Armbian) em que o overlay carrega, o backlight acende e o
  painel é detectado, mas a tela fica preta. Não achei confirmação de que
  isso foi corrigido no 6.18. Se acontecer:
  1. desconecte o HDMI e adicione `extraargs=video=HDMI-A-1:d` em
     `/boot/armbianEnv.txt`;
  2. teste com o kernel `legacy` (6.12) e `edge` pelo `armbian-config`;
  3. guarde a saída de `dmesg` e de `cat /sys/kernel/debug/dri/0/state` para
     investigar o device tree.
- **Memória.** Home Assistant (cerca de 500 MB) mais Chromium (500 a 700 MB)
  ocupam quase tudo em 2 GB. Evite rodar aqui serviços pesados como Frigate;
  câmeras devem entrar por stream direto (RTSP/go2rtc).
- **GPU.** A Mali-400 usa o driver livre `lima`. Se o Chromium travar ou
  ficar lento, acrescente `--disable-gpu` em
  `/usr/local/bin/ha-kiosk-browser`.
- **Cartão SD.** O banco de dados do Home Assistant escreve bastante. Use um
  cartão de boa qualidade e reduza `purge_keep_days` do `recorder`.

## Referências

- [Armbian: Pine A64 / A64+](https://www.armbian.com/pine64/)
- [Overlay do LCD no Armbian](https://github.com/armbian/build/tree/main/patch/kernel/archive/sunxi-6.18/overlay_64)
- [Home Assistant: fim do suporte a Core, Supervised e 32 bits](https://www.home-assistant.io/blog/2025/05/22/deprecating-core-and-supervised-installation-methods-and-32-bit-systems/)
- [Relatos do LCD em branco (fórum DietPi)](https://dietpi.com/forum/t/how-to-enable-7inch-lcd-on-pine64/22328)
