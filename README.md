# LCD 7" da Pine64 no kernel 6.18

Faz o LCD de 7" original da Pine64 (painel DSI Feiyang FY07024DI26A30-D, 1024x600, touch Goodix GT911) funcionar em uma Pine64 Plus 2 GB (Allwinner A64, PMIC AXP803) com Armbian.

Testado em 18/12/2026 no Debian trixie com o kernel `6.18.68-current-sunxi64`.

| Parte | Estado |
|---|---|
| Imagem | 1024x600 a 60 Hz |
| Backlight | Acende sozinho no boot, em 12,5% |
| Touch | Alinhado com a imagem, até 5 dedos registrados |

São três peças, e as três são necessárias:

1. **Overlay** (`pine64-lcd7-touch.dts`): descreve painel, backlight, touch e reguladores.
2. **Módulo do painel** (`panel-feiyang/`): o driver do kernel com o modo de vídeo corrigido. Sem ele, a tela fica preta.
3. **Regra do udev** (`90-axp-2a.rules`): sobe o limite de entrada do AXP803 de 1,5 A para 2 A. Sem ela, a placa caía com a tela acesa.

## Instalação

Na placa, dentro deste repositório. Use uma fonte que entregue 2 A de verdade.

Dependências:

```bash
sudo apt install dkms linux-image-current-sunxi64 linux-dtb-current-sunxi64 linux-headers-current-sunxi64
```

Se o kernel foi atualizado, reinicie antes de continuar. Módulo do painel:

```bash
sudo cp -rT panel-feiyang /usr/src/panel-feiyang-1.0 && sudo dkms install panel-feiyang/1.0 -k $(uname -r)
```

Limite de 2 A:

```bash
sudo cp 90-axp-2a.rules /etc/udev/rules.d/ && sudo udevadm control --reload
```

Overlay (altera o `/boot`, por isso o backup):

```bash
sudo cp /boot/armbianEnv.txt /boot/armbianEnv.txt.bak && sudo armbian-add-overlay pine64-lcd7-touch.dts
```

Se o `armbianEnv.txt` tiver `overlays=pine64-7inch-lcd`, remova esse overlay: os dois configuram o mesmo hardware. Depois, `sync` e reinicie.

Para desfazer, restaure o `armbianEnv.txt.bak`, apague a regra do udev e rode `sudo dkms remove panel-feiyang/1.0 --all`.

**Ao atualizar o kernel**, atualize os headers junto e confira com `sudo dkms status` antes de reiniciar.

## Verificação

```bash
cat /sys/class/drm/card0-DSI-1/{status,enabled,modes}                 # connected, enabled, 1024x600
cat /sys/class/power_supply/axp813-ac/input_current_limit             # 2000000
/usr/sbin/modinfo -n panel-feiyang-fy07024di26a30d                        # .../updates/dkms/...
sudo dmesg | grep -i goodix                                           # ID 911
```

A mensagem `goodix_911_cfg.bin failed with error -2` é esperada: o touch usa a configuração gravada no chip.

## O que deu errado e por quê

### Backlight apagado
No 6.18.64, o DRM era embutido (`=y`) e `BACKLIGHT_CLASS_DEVICE` era módulo (`=m`). Nessa combinação, `drm_panel_of_backlight()` vira uma função vazia e o painel nunca liga a luz. O 6.18.68 já traz `BACKLIGHT_CLASS_DEVICE=y`.

### Tela preta com a luz acesa
Com 24 bpp em 4 lanes, o PLL-MIPI precisa rodar a 6 vezes o pixel clock. O modo original do driver pede 55 MHz, ou seja, 330 MHz, mas desde o v6.9 o kernel impõe um mínimo de 500 MHz a esse PLL. O painel recebia 86 a 87 Hz em vez de 60.

Isso não se corrige no overlay, porque o modo fica no código do driver. A correção usa 83,5 MHz (501 MHz no PLL) e aumenta o intervalo horizontal, o que mantém o tempo de linha original (26,2 us) e os 60 Hz:

| | Original | Corrigido |
|---|---|---|
| `clock` | 55000 | 83500 |
| `htotal` | 1444 | 2191 |

Modos testados no painel:

| Clock | htotal | Taxa | Tela |
|---|---|---|---|
| 83,5 MHz | 2191 | 60 Hz | Exibe, cores limpas (**escolhido**) |
| 83,5 MHz | 2629 | 50 Hz | Exibe |
| 99 MHz | 2598 | 60 Hz | Preta |
| 110 MHz | 2887 | 60 Hz | Preta |

### Placa caindo e cores trocadas
Sob carga, a placa caía e linhas inteiras mudavam de cor:

| Limite de entrada | Backlight | Teste dos modos com carga |
|---|---|---|
| 1,5 A | 12,5% | Caiu |
| 1,5 A | Apagado | Aguentou |
| 2 A | 12,5% | Aguentou (2 rodadas) |

O driver `axp20x_ac_power` não lê esse limite do device tree, por isso a regra do udev.

### Touch
Com o overlay pronto do Armbian (`pine64-7inch-lcd`), o ID do chip era ilegível e a faixa de coordenadas, absurda. Com este overlay, que declara `irq-gpios` e `reset-gpios`, o chip responde como GT911. Os eixos vinham girados 180° em relação à imagem, o que `touchscreen-inverted-x` e `touchscreen-inverted-y` corrigem.

## O que ainda é palpite

- **Alimentação:** os 1,5 A são a causa provável das quedas e das cores trocadas, mas foram poucas rodadas.
- **Touch:** provavelmente foi o `irq-gpios` que resolveu, por permitir o reset do chip. Não foi testado isoladamente.
- **Modos acima de 83,5 MHz:** não se sabe se o limite é do painel ou do DSI do A64.
- **Taxa de 86 a 87 Hz:** a conta simples com o PLL em 500 MHz daria cerca de 91 Hz. A diferença não foi explicada.
- **Brilho acima de 12,5%:** não foi testado com 2 A. Antes de subir, use uma fonte de 5 V / 3 A com cabo curto e grosso.

## Ferramentas

Rodam na placa sem `sudo`, com o usuário nos grupos `video` e `input`.

| Arquivo | O que faz |
|---|---|
| `toque.py [segundos]` | Mostra os toques na tela, com 5 alvos que ficam verdes ao acertar |
| `teste-modo.py <clock_kHz> <htotal> <segundos> [id]` | Aplica um modo temporário, desenha barras e mede a taxa real |
| `varre-modos.sh` | Compara os modos de 60 e 50 Hz, parados e com carga (~30 s) |
| `carga.sh` | Carga em etapas, com o backlight apagado (~45 s) |

`teste-modo.py` e `varre-modos.sh` precisam da tela livre, sem ambiente gráfico. Os testes de carga podem derrubar a placa se a alimentação for fraca: rode `sync` antes.

## Origem dos arquivos

- `panel-feiyang/panel-feiyang-fy07024di26a30d.c` vem do kernel Linux v6.18 e mantém a licença indicada no cabeçalho. O primeiro commit traz o arquivo original, então `git log -p` mostra exatamente o que mudou.
- `pine64-lcd7-touch.original.dts` é a primeira versão do overlay, guardada para comparação. A versão final remove o que o dtb base já define.
