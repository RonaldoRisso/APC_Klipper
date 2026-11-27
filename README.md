# APC_Klipper

**[🇧🇷 Leia em Português (Brasil) — clique aqui](#pt-br)**

USB UPS monitoring for Klipper printers using Mainsail, with optional Telegram alerts and live status queries.

## UPS compatibility

### UPS compatibility matrix

| APC model | Rated capacity | Protocol ID | APC_Klipper status |
|---|---:|---|---|
| BZ1500PBI-BR | 1500 VA | 190 (0xBE) | Validated |
| BZ1500-BR | 1500 VA | To confirm on hardware | Priority candidate — NUT reference |
| BZ1500BI-BR | 1500 VA | To confirm | Candidate — ApcCtrl reference |
| BZ2200I-BR | 2200 VA | 183 (0xB7), reference | Decoder implemented — hardware validation pending |
| BZ2200BI-BR | 2200 VA | 191 (0xBF), reference | Decoder implemented — hardware validation pending |
| BZ1200BI-BR | 1200 VA | To confirm | Candidate — USB models |
| BZ1200-BR | 1200 VA | To confirm | Candidate — USB models |

Only the BZ1500PBI-BR has been validated with APC_Klipper (USB serial 051d:c812). The 183 and 191 decoders are implemented from NUT reference coefficients, but have not been validated on physical hardware. Other candidates are not implemented. A matching USB identifier alone does not establish telemetry compatibility.

The monitor automatically recognizes protocol IDs 183, 190 and 191 on USB serial 051d:c812. Each profile uses its own calibration and rated capacity. The dashboard title changes to APC 1500VA or APC 2200VA after detection. Unknown frames are rejected; no commands are sent to the UPS.

### International UPS families (via optional NUT backend)

| Manufacturer | UPS family / examples | NUT driver |
|---|---|---|
| APC | Back-UPS ES, RS, BR, BX and Pro | usbhid-ups, model dependent |
| APC | Smart-UPS, Smart-UPS X | usbhid-ups / apcsmart |
| CyberPower | USB UPS models | usbhid-ups, model dependent |
| Eaton | USB UPS models | usbhid-ups, model dependent |
| Tripp Lite | USB UPS models | usbhid-ups / tripplite_usb |
| Powercom | USB UPS models | usbhid-ups / powercom, model dependent |
| Dell, Belkin and other brands | Models listed by NUT | Model dependent |

The NUT backend is implemented in version 0.3.0; these families are potential compatibility targets, not individually validated APC_Klipper models. A configured NUT server is required. Check the [NUT hardware compatibility list](https://networkupstools.org/stable-hcl.html) for the exact model and interface.

### Roadmap

- Validate the newly implemented 2200 VA profiles against physical hardware.
- Validate the optional NUT backend with international UPS models and additional brands.
- Validate telemetry against real hardware before marking a model as supported.

References: [NUT microsol-apc documentation](https://networkupstools.org/docs/man/microsol-apc.html), [NUT protocol source](https://github.com/networkupstools/nut/blob/master/drivers/microsol-apc.h), [ApcCtrl](https://sourceforge.net/projects/apcctrl/).

Community testing is welcome. Please open a GitHub issue with the exact UPS model, rated VA, USB VID/PID (from `lsusb`), operating system and relevant monitor logs. Remove credentials and serial numbers before posting. Do not run two serial monitors simultaneously.


## Screenshots

The screenshots retain the original Brazilian Portuguese interface. The actual APC panel follows Mainsail's language (English or Brazilian Portuguese); unsupported languages fall back to English. Telegram uses the language selected during setup.

![Mainsail dashboard with APC UPS telemetry](dashboard.png)

*Mainsail dashboard with the APC panel and optional PW OFF shortcut enabled.*

![APC panel in Brazilian Portuguese and English](panel-pt-en.png)

*Illustrative comparison of the two supported interface languages.*

## Features

- Read-only USB UPS telemetry: mains/battery status, input and output voltage, estimated active power, battery voltage, estimated battery charge, and apparent load (VA / rated capacity).
- Repositionable Mainsail dashboard panel with native collapse and layout controls.
- Optional Telegram notifications for power loss/restoration, USB communication loss/restoration, and estimated battery thresholds (30% and 15%).
- Telegram /status and persistent status-query button.
- No automatic shutdown, no UPS power commands, and no modification of Mainsail frontend files.

## Installation

Requirements: Debian/Ubuntu/Armbian, systemd, Nginx with http_sub_module, Python 3, Git, sudo, and an existing Mainsail/Klipper/Moonraker installation. Install while the printer is idle. Stop other UPS serial monitors manually. Do not install alongside APC_Voron.

```bash
git clone https://github.com/RonaldoRisso/APC_Klipper.git
cd APC_Klipper
bash install.sh
```

At the first prompt, select `en` for English (default) or `pt` for Brazilian Portuguese. This also sets the initial Telegram language. Existing Telegram settings are preserved on updates.

Default Nginx site: /etc/nginx/sites-available/mainsail. For a nonstandard deployment, use MAINSAIL_NGINX_SITE=/absolute/path bash install.sh and the same environment variable for subsequent update and removal. Only a single server block is supported.

## First-use configuration (required for dashboard)

Add this harmless placeholder to printer.cfg, then restart Klipper while idle:

```ini
[gcode_macro APC_KLIPPER]
description: Visual anchor for APC UPS panel
gcode:
    G4 P0
```

1. In Mainsail interface settings, create a macro group named exactly **APC_UPS**.
2. Add only the macro APC_KLIPPER to that group.
3. Enable it in standby, printing and paused states.
4. Enable the group in the dashboard layout for each desired screen size.
5. Refresh the browser (Ctrl+F5).

![Macro group configuration example](macro-group_.png)

*Use the group name **APC_UPS** and macro **APC_KLIPPER** when configuring the project.*

The APC panel detects Mainsail's configured language when available. To override it in the current browser, enter `localStorage.setItem('apc-klipper.language','en'); location.reload()` in the browser console (use `pt` for Portuguese). Remove the key to restore automatic detection.

The telemetry is embedded inside this group's native card. Drag the group in the layout settings to move the UPS panel. If the group is hidden, the panel is hidden too; monitoring and Telegram continue.

## First-use Telegram configuration (optional)

Each installation uses its own Telegram bot token and numeric chat ID. No personal credentials are supplied.

1. Create your own bot using @BotFather and /newbot.
2. Open a conversation with your bot and send /start.
3. Obtain your own numeric chat ID (for example via @userinfobot).
4. When the installer asks whether to configure Telegram, answer s or y, then enter your token and chat ID. The token prompt is hidden.

You may also configure it later:

```bash
cd ~/APC_Klipper
bash configure-telegram.sh
```

Credentials are stored locally at /etc/apc-klipper/telegram.json with restricted permissions. They are not committed to Git. Do not publish your token. Send /status or tap the persistent Check status / Consultar status button. To change the bot language, run `bash configure-telegram.sh` again and select your preferred language. Responses are restricted to the configured chat. No inbound port forwarding is required. Internet loss can delay or lose notifications; the queue is bounded and held in RAM.

## Optional PW OFF shortcut (advanced)

Disabled by default. Only use this feature if your printer already has a correctly configured and tested native Mainsail output control labeled exactly PW OFF. The project does not create or configure GPIO pins. This manual control may immediately cut printer power; it is not a UPS shutdown command.

### Example hardware configuration: MKS-PWC

The PW OFF shortcut requires a physical power-management or shutdown module connected to the appropriate control pin of the printer controller. The hardware used in the example installation is an **MKS-PWC**.

Example Klipper configuration in `printer.cfg` for the original installation:

```ini
[output_pin PW_OFF]
# Output used to switch off the power supply
pin: PA13
value: 1
shutdown_value: 0
```

This is an `output_pin` configuration, not a G-code macro. PA13 is specific to the example controller and wiring; it is not a universal pin assignment. Verify the controller and MKS-PWC documentation, pin availability, electrical compatibility, wiring and active polarity before using this example. The initial value is 1 and the Klipper shutdown value is 0; ensure these states are appropriate for your hardware. Never connect mains voltage directly to a GPIO. Install and test the power module with the printer idle, following the manufacturer's safety instructions. The APC_Klipper shortcut only operates the existing Mainsail control; the UPS itself is not switched off by this feature.

Keep the Miscellaneous panel enabled. To opt in on the current browser, open developer tools (F12), select Console and enter:

```javascript
localStorage.setItem('apc-klipper.enable-power','true'); location.reload()
```

Disable it with:

```javascript
localStorage.removeItem('apc-klipper.enable-power'); location.reload()
```

The shortcut is hidden when the original control is absent or unavailable. Confirmation is required before forwarding a click. Do not test during printing or with heaters active.

## Update, diagnostics and removal

```bash
cd ~/APC_Klipper
bash update.sh
```

```bash
systemctl status apc-klipper apc-klipper-telegram --no-pager
cat /run/apc-klipper/status.json
sudo journalctl -u apc-klipper -n 50 --no-pager
```

Test Telegram:

```bash
sudo -u apc-klipper /usr/bin/python3 /opt/apc-klipper/telegram_notify.py --test
```

Uninstall:

```bash
cd ~/APC_Klipper
bash uninstall.sh
```

Remove the APC_UPS macro group and APC_KLIPPER macro manually if no longer needed. Telegram credentials remain locally; optionally remove /etc/apc-klipper after uninstalling. Refresh Mainsail.

## International UPS support via NUT (optional)

APC_Klipper can now read an existing [Network UPS Tools (NUT)](https://networkupstools.org/) server using the read-only `upsc` client. This enables potential compatibility with APC Back-UPS and Smart-UPS, CyberPower, Eaton, Tripp Lite and other models supported by NUT. Check the [NUT hardware compatibility list](https://networkupstools.org/stable-hcl.html) for the exact model and driver. NUT compatibility does not mean that APC_Klipper has been physically tested with that model.

Configure the NUT server and appropriate UPS driver separately. The following commands assume that the NUT server is already operational and the UPS is named `ups`:

```bash
sudo apt-get install nut-client
upsc -l localhost
upsc ups@localhost
cd ~/APC_Klipper
bash configure-backend.sh nut ups@localhost
```

Replace `ups@localhost` with the actual UPS name and server. The default backend remains the original Brazilian APC serial monitor. To return to it:

```bash
bash configure-backend.sh serial
```

The selection persists across updates. Do not run NUT and the direct serial monitor against the same USB device simultaneously. APC_Klipper does not configure NUT drivers, issue shutdown commands or modify NUT settings. Missing measurements are displayed as unavailable; active power is not inferred from VA. The panel displays the manufacturer and nominal VA reported by NUT when available. The NUT load percentage follows the driver's definition. This backend awaits physical integration testing.


## Limitations and safety

Telemetry is not a calibrated power meter or battery management system. Battery percentage is voltage-derived and can vary abruptly under load or charging. Do not rely on it for safety-critical or automated shutdown decisions. USB loss reports OFFLINE. The dashboard uses DOM integration rather than an official plugin API; future Mainsail changes may require adjustments.

## License and credits

GPL-2.0-or-later; see LICENSE. APC protocol formulas adapted from [Network UPS Tools microsol-apc.h](https://github.com/networkupstools/nut/blob/master/drivers/microsol-apc.h), Copyright (C) 2004 Silvino B. Magalhaes, 2019 Roberto Panerai Velloso, 2021 Ygor A. S. Regados.

Independent community project; not affiliated with APC, Klipper, Mainsail or NUT. Contributions and compatibility reports welcome. Never include credentials or private configuration in issues.

---

<a name="pt-br"></a>

# APC_Klipper — Português (Brasil)

Monitoramento de nobreak via USB para impressoras Klipper que utilizam Mainsail, com alertas opcionais e consultas de status em tempo real pelo Telegram.

## Compatibilidade de nobreaks

### Matriz de compatibilidade de nobreaks

| Modelo APC | Potência nominal | ID do protocolo | Situação no APC_Klipper |
|---|---:|---|---|
| BZ1500PBI-BR | 1500 VA | 190 (0xBE) | Validado |
| BZ1500-BR | 1500 VA | A confirmar no hardware | Candidato prioritário — referência NUT |
| BZ1500BI-BR | 1500 VA | A confirmar | Candidato — referência ApcCtrl |
| BZ2200I-BR | 2200 VA | 183 (0xB7), referência | Decodificador implementado — validação física pendente |
| BZ2200BI-BR | 2200 VA | 191 (0xBF), referência | Decodificador implementado — validação física pendente |
| BZ1200BI-BR | 1200 VA | A confirmar | Candidato — modelos com USB |
| BZ1200-BR | 1200 VA | A confirmar | Candidato — modelos com USB |

Somente o BZ1500PBI-BR foi validado com o APC_Klipper (serial USB 051d:c812). Os decodificadores 183 e 191 foram implementados com os coeficientes de referência do NUT, mas ainda não foram validados em hardware físico. Os demais candidatos não foram implementados. O mesmo identificador USB não garante compatibilidade da telemetria.

O monitor identifica automaticamente os protocolos 183, 190 e 191 na serial USB 051d:c812. Cada perfil utiliza sua calibração e potência nominal. O título do painel muda para APC 1500VA ou APC 2200VA após a detecção. Quadros desconhecidos são descartados; nenhum comando é enviado ao nobreak.

### Linhas internacionais de nobreaks (via backend NUT opcional)

| Fabricante | Linha / exemplos de nobreaks | Driver NUT |
|---|---|---|
| APC | Back-UPS ES, RS, BR, BX e Pro | usbhid-ups, conforme modelo |
| APC | Smart-UPS, Smart-UPS X | usbhid-ups / apcsmart |
| CyberPower | Modelos USB | usbhid-ups, conforme modelo |
| Eaton | Modelos USB | usbhid-ups, conforme modelo |
| Tripp Lite | Modelos USB | usbhid-ups / tripplite_usb |
| Powercom | Modelos USB | usbhid-ups / powercom, conforme modelo |
| Dell, Belkin e outras marcas | Modelos listados pelo NUT | Conforme modelo |

O backend NUT foi implementado na versão 0.3.0; essas linhas são possibilidades de compatibilidade, não modelos individualmente validados no APC_Klipper. É necessário um servidor NUT configurado. Consulte a [lista de compatibilidade do NUT](https://networkupstools.org/stable-hcl.html) para verificar o modelo exato e a interface.

### Plano de expansão

- Validar os novos perfis de 2200 VA em hardware físico.
- Validar o backend NUT opcional com modelos internacionais e outras marcas.
- Validar a telemetria em hardware real antes de classificar um modelo como suportado.

Referências: [Documentação do NUT microsol-apc](https://networkupstools.org/docs/man/microsol-apc.html), [Código-fonte do protocolo no NUT](https://github.com/networkupstools/nut/blob/master/drivers/microsol-apc.h), [ApcCtrl](https://sourceforge.net/projects/apcctrl/).

Testes da comunidade são bem-vindos. Abra uma issue no GitHub com o modelo exato do nobreak, potência nominal em VA, VID/PID USB (obtido com `lsusb`), sistema operacional e logs relevantes do monitor. Remova credenciais e números de série antes de publicar. Não execute dois monitores seriais simultaneamente.


## Capturas de tela

As imagens foram mantidas no português brasileiro original. O painel APC acompanha o idioma do Mainsail (inglês ou português brasileiro); idiomas não suportados utilizam inglês. O Telegram utiliza o idioma escolhido na configuração.

![Dashboard do Mainsail com telemetria APC](dashboard.png)

*Dashboard do Mainsail com o painel APC integrado e o atalho opcional PW OFF habilitado.*

![Painel APC em português brasileiro e inglês](panel-pt-en.png)

*Comparação ilustrativa dos dois idiomas suportados pela interface.*

## Funcionalidades

- Telemetria USB do nobreak somente para leitura: estado rede/bateria, tensão de entrada e saída, potência ativa estimada, tensão da bateria, carga estimada da bateria e utilização em potência aparente (VA / potência nominal).
- Painel reposicionável no dashboard do Mainsail, com controles nativos de layout e recolhimento.
- Notificações opcionais pelo Telegram: queda e retorno da energia, perda e retorno da comunicação USB e limites estimados de bateria (30% e 15%).
- Comando /status e botão permanente de consulta pelo Telegram.
- Sem desligamento automático, sem comandos de controle de energia enviados ao nobreak e sem modificar os arquivos originais da interface do Mainsail.

## Instalação

Pré-requisitos: Debian/Ubuntu/Armbian, systemd, Nginx com http_sub_module, Python 3, Git, sudo e uma instalação existente do Mainsail/Klipper/Moonraker. Instale com a impressora ociosa. Encerre manualmente outros monitores seriais do nobreak. Não instale junto com o APC_Voron.

```bash
git clone https://github.com/RonaldoRisso/APC_Klipper.git
cd APC_Klipper
bash install.sh
```

Na primeira pergunta, escolha `en` para inglês (padrão) ou `pt` para português brasileiro. Isso também define o idioma inicial do Telegram. As configurações existentes do Telegram são preservadas nas atualizações.

Arquivo de configuração padrão do site Nginx: /etc/nginx/sites-available/mainsail. Para uma instalação não padronizada, utilize MAINSAIL_NGINX_SITE=/caminho/absoluto bash install.sh e a mesma variável de ambiente nas futuras atualizações e remoções. Apenas um bloco server é suportado.

## Configuração no primeiro uso (obrigatória para o painel)

Adicione esta macro de referência, que não realiza nenhuma ação efetiva, ao printer.cfg. Reinicie o Klipper com a impressora ociosa:

```ini
[gcode_macro APC_KLIPPER]
description: Visual anchor for APC UPS panel
gcode:
    G4 P0
```

1. Nas configurações da interface do Mainsail, crie um grupo de macros chamado exatamente **APC_UPS**.
2. Adicione somente a macro APC_KLIPPER a esse grupo.
3. Habilite sua exibição nos estados de espera, impressão e pausa.
4. Habilite o grupo no layout do dashboard para cada tamanho de tela desejado.
5. Atualize o navegador (Ctrl+F5).

![Exemplo de configuração do grupo de macros](macro-group_.png)

*Ao configurar o projeto, utilize o grupo **APC_UPS** e a macro **APC_KLIPPER**.*

O painel APC detecta o idioma configurado no Mainsail quando disponível. Para forçar um idioma no navegador atual, execute `localStorage.setItem('apc-klipper.language','pt'); location.reload()` no console (use `en` para inglês). Remova a chave para restaurar a detecção automática.

A telemetria será inserida dentro do quadro nativo desse grupo. Arraste o grupo nas configurações de layout para movimentar o painel do nobreak. Se o grupo estiver oculto, o painel também ficará oculto; o monitoramento e o Telegram continuarão funcionando.

## Configuração do Telegram no primeiro uso (opcional)

Cada instalação utiliza seu próprio token de bot do Telegram e Chat ID numérico. Nenhuma credencial pessoal é fornecida pelo projeto.

1. Crie seu próprio bot utilizando @BotFather e o comando /newbot.
2. Abra uma conversa com seu bot e envie /start.
3. Obtenha seu próprio Chat ID numérico (por exemplo, através do @userinfobot).
4. Quando o instalador perguntar se deseja configurar o Telegram, responda s ou y e informe seu token e Chat ID. Os caracteres do token ficam ocultos durante a digitação.

Também é possível configurar posteriormente:

```bash
cd ~/APC_Klipper
bash configure-telegram.sh
```

As credenciais são armazenadas localmente em /etc/apc-klipper/telegram.json, com permissões restritas. Não são incluídas no Git. Não publique seu token. Envie /status ou pressione o botão permanente Consultar status / Check status. Para mudar o idioma do bot, execute `bash configure-telegram.sh` novamente e escolha o idioma desejado. As respostas são restritas ao chat configurado. Não é necessário redirecionar portas de entrada no roteador. A perda de internet pode atrasar ou impedir notificações; a fila é limitada e mantida na memória RAM.

## Atalho PW OFF opcional (avançado)

Desabilitado por padrão. Utilize este recurso somente se sua impressora já possuir um controle de saída nativo do Mainsail chamado exatamente PW OFF, corretamente configurado e testado. O projeto não cria nem configura pinos GPIO. Esse controle manual pode cortar imediatamente a alimentação da impressora; não é um comando de desligamento do nobreak.

### Exemplo de configuração de hardware: MKS-PWC

O atalho PW OFF exige uma placa física de gerenciamento de energia ou desligamento conectada ao pino de controle correto da placa da impressora. O hardware utilizado na instalação de exemplo é uma **MKS-PWC**.

Exemplo de configuração do Klipper no `printer.cfg`, utilizado na instalação original:

```ini
[output_pin PW_OFF]
##Define a saida para desligar a fonte
pin: PA13
value: 1
shutdown_value: 0
```

Esta é uma configuração `output_pin`, não uma macro G-code. O PA13 é específico da placa controladora e da ligação do exemplo, não sendo uma atribuição universal. Confira a documentação da controladora e da MKS-PWC, a disponibilidade do pino, a compatibilidade elétrica, a ligação e a polaridade de acionamento antes de utilizar este exemplo. O valor inicial é 1 e o valor em caso de shutdown do Klipper é 0; confirme que esses estados são adequados ao seu hardware. Nunca conecte a tensão da rede elétrica diretamente a um GPIO. Instale e teste o módulo com a impressora ociosa, seguindo as instruções de segurança do fabricante. O atalho do APC_Klipper apenas aciona o controle existente no Mainsail; ele não desliga o próprio nobreak.

Mantenha o painel Diversos habilitado. Para ativar o recurso no navegador atual, abra as ferramentas de desenvolvedor (F12), selecione Console e execute:

```javascript
localStorage.setItem('apc-klipper.enable-power','true'); location.reload()
```

Para desabilitar:

```javascript
localStorage.removeItem('apc-klipper.enable-power'); location.reload()
```

O atalho fica oculto quando o controle original está ausente ou indisponível. É necessária confirmação antes de encaminhar um clique. Não teste durante uma impressão ou com os aquecedores ativos.

## Atualização, diagnóstico e remoção

Atualizar:

```bash
cd ~/APC_Klipper
bash update.sh
```

Diagnóstico:

```bash
systemctl status apc-klipper apc-klipper-telegram --no-pager
cat /run/apc-klipper/status.json
sudo journalctl -u apc-klipper -n 50 --no-pager
```

Testar Telegram:

```bash
sudo -u apc-klipper /usr/bin/python3 /opt/apc-klipper/telegram_notify.py --test
```

Desinstalar:

```bash
cd ~/APC_Klipper
bash uninstall.sh
```

Remova manualmente o grupo de macros APC_UPS e a macro APC_KLIPPER se não forem mais necessários. As credenciais do Telegram permanecem localmente; opcionalmente, remova /etc/apc-klipper após a desinstalação. Atualize o Mainsail.

## Suporte internacional via NUT (opcional)

O APC_Klipper agora pode consultar um servidor [Network UPS Tools (NUT)](https://networkupstools.org/) existente por meio do cliente `upsc`, somente para leitura. Isso permite compatibilidade potencial com APC Back-UPS e Smart-UPS, CyberPower, Eaton, Tripp Lite e outros modelos suportados pelo NUT. Consulte a [lista de compatibilidade do NUT](https://networkupstools.org/stable-hcl.html) para verificar o modelo exato e o driver. Compatibilidade com NUT não significa que o equipamento tenha sido testado fisicamente com o APC_Klipper.

Configure separadamente o servidor NUT e o driver adequado. Os comandos abaixo pressupõem um servidor NUT funcionando e um nobreak chamado `ups`:

```bash
sudo apt-get install nut-client
upsc -l localhost
upsc ups@localhost
cd ~/APC_Klipper
bash configure-backend.sh nut ups@localhost
```

Substitua `ups@localhost` pelo nome e servidor reais do nobreak. O backend padrão continua sendo o monitor serial APC brasileiro original. Para retornar a ele:

```bash
bash configure-backend.sh serial
```

A seleção permanece nas atualizações. Não execute o NUT e o monitor serial direto no mesmo dispositivo USB simultaneamente. O APC_Klipper não configura drivers NUT, não envia comandos de desligamento nem altera as configurações do NUT. Medições ausentes aparecem como indisponíveis; potência ativa não é inferida de VA. O painel exibe o fabricante e a potência nominal em VA informados pelo NUT, quando disponíveis. A porcentagem de utilização segue a definição do driver NUT. Este backend aguarda testes de integração física.


## Limitações e segurança

A telemetria não substitui um medidor de potência calibrado nem um sistema de gerenciamento de baterias. A porcentagem da bateria é estimada a partir da tensão e pode variar abruptamente sob carga ou durante o carregamento. Não utilize essa estimativa para decisões críticas de segurança ou desligamento automático. A perda da comunicação USB é indicada como OFFLINE. O painel utiliza integração com o DOM em vez de uma API oficial de plugins; alterações futuras no Mainsail podem exigir ajustes.

## Licença e créditos

GPL-2.0-or-later; consulte LICENSE. Fórmulas do protocolo APC adaptadas do [Network UPS Tools microsol-apc.h](https://github.com/networkupstools/nut/blob/master/drivers/microsol-apc.h), Copyright (C) 2004 Silvino B. Magalhaes, 2019 Roberto Panerai Velloso, 2021 Ygor A. S. Regados.

Projeto comunitário independente, sem vínculo oficial com APC, Klipper, Mainsail ou NUT. Contribuições e relatos de compatibilidade são bem-vindos. Nunca inclua credenciais ou configurações privadas nas issues.
