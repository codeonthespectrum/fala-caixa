# SOP Executável: Onboarding Raio-X (15 min), Check-in D7 e Conversão D14 — Fala, Caixa!

> **Escopo:** Ponte operacional **Keep & Conversão (`L3`, `G1`, `G3`)** para os primeiros **5 a 15 pilotos/clientes Nextar** do *Fala, Caixa!* — eliminando o *Great Sales Disconnect* entre o Discovery (`FAL-4` / `FAL-5` / `FAL-10`) e a conversão paga.  
> **Aderência Travada (`FAL-1` / `FAL-2`):** **100% Nextar (modo 100% Somente-Leitura)** · **14 dias grátis sem cartão + Raio-X em 15 min (< 24h)** · **Até 2 números autorizados** · ***Fair Use* 300 consultas/mês** · **Lote Fundador R$ 97/mês** *(10 primeiras lojas, travado 12 meses)* vs. **Tabela R$ 147/mês** · **Garantia "Se Paga 3× no 1º Mês"** (`≥ R$ 291` no Fundador | `≥ R$ 441` na Tabela).  
> **REGRA DE SEGURANÇA INEGOCIÁVEL:** **PROIBIDO enviar qualquer mensagem externa real para clientes sem aprovação explícita do Board.**

---

## 0. Portões Obrigatórios Antes de Iniciar o D0 (Zero Variância)

Não inicie nenhum onboarding antes de validar os 3 portões abaixo:

1. **Portão Técnico (`FAL-8` Verde):**
   - Disparo diário das `08h00` via Hermes (`127.0.0.1:3001`) validado sem erro de conexão (`Errno 61`).
   - Resumo diário enxugado (sem *Alarm Fatigue*) e custo por loja (`store_id`) instrumentado.
2. **Portão Comercial (`L2` / `FAL-10`):**
   - Lead passou pelo Discovery de 15 min com ficha `BID → PIC` preenchida (Gap quantificado em `R$` ou `h/sem`), semáforo `MEDDPICC` **🟢 Qualificado** (ou **🟡 Recuperável** com trava resolvida) e **Recomendação Executiva enviada em ≤ 2h**.
   - Se o cliente não usa Nextar, não lança preço de custo/fiado no Nextar ("cadastro morto") ou exige escrita no PDV / disparo automático para devedores: **não ativar** — aplicar o encerramento elegante de `FAL-10`.
3. **Portão de Linguagem e Escopo (*Zero Buzzwords* & *Zero Scope Creep*):**
   - **Proibido nos textos para o lojista:** *"IA"*, *"inteligência artificial"*, *"SaaS"*, *"automação"*, *"algoritmo"*, *"motor"*, *"bot"* e emojis de robô. Fale como gerente de bolso no WhatsApp.
   - **Proibido prometer fora do escopo:** outros ERPs agora, alterar preço/dar baixa no Nextar, mandar cobrança automática direto para o cliente do lojista, DRE/XML/fiscal ou limpeza manual de cadastro. Se pedir, recuse com elegância e registre na coluna `pedido_fora_escopo_backlog` de `docs/ops/tracker-pilotos-d0-d14.csv`.

---

## 1. SOP de Onboarding "Raio-X do Caixa" em 15 Minutos (D0 < 24h | Meta L3)

**Meta de SLA (`L3`):** Toda loja que responder `"OK, pode ativar"` deve receber o **1º Raio-X real no WhatsApp em menos de 24 horas** (idealmente na própria ligação/bloco de 15 minutos).

### Pré-Flight (5 minutos antes de chamar o cliente)
- [ ] Abrir a ficha `BID → PIC` da loja para ter em mãos: nome do decisor, Gap em `R$`, meta de margem combinada, Chave PIX e 2º número autorizado (se houver).
- [ ] Garantir que o gateway Hermes (`falacaixa`, porta `3001`) está rodando e que o Painel Admin local está aberto:
  ```bash
  PYTHONPATH=src python3 -m nex_alerts.admin_web
  ```
  Acessar `http://127.0.0.1:8080` e autenticar com o `FALACAIXA_ADMIN_TOKEN`.
- [ ] Abrir `docs/ops/tracker-pilotos-d0-d14.csv` na linha do próximo slot disponível (`PILOTO-01` a `PILOTO-05`).

### Checklist Minuto a Minuto (`0–15 min`)

| Janela | Etapa | Ação Executável Exata | Critério de OK |
| :---: | :--- | :--- | :--- |
| **`0–3 min`** | **Alinhamento & Coleta** | Confirmar por call ou WhatsApp que a conexão é **100% somente-leitura** (nunca altera preço nem mexe no caixa) e coletar os **4 dados obrigatórios**:<br>1. **E-mail e senha** (ou token) de acesso ao **Nextar Web**.<br>2. **Meta de margem (%)** desejada (padrão `30%`).<br>3. **Chave PIX exata** da loja (CPF, CNPJ, telefone ou aleatória).<br>4. **WhatsApp do Dono** + **2º Número Autorizado** (sócio/gerente — máx. 2 números). | Os 4 itens conferidos em mãos antes de abrir o cadastro. |
| **`3–7 min`** | **Cadastro no Painel Admin** | No Painel Admin (`http://127.0.0.1:8080`), preencher o card **`+ Nova Loja (Trial 14 dias)`**:<br>• **Nome da Loja:** `store_name`<br>• **Sistema do Caixa:** `Nextar (Web Read-Only)` (`nex_web`)<br>• **Margem Alvo (%):** valor combinado (ex.: `30`)<br>• **E-mail / Senha / Token do Nextar:** credenciais coletadas<br>• **Chave PIX da Loja:** `pix_key`<br>• **WhatsApp do Dono:** formato `55 + DDD + número` (`owner_phone`)<br>• **Nome do Dono:** `owner_name`<br>• **Status Inicial:** `Trial (14 dias grátis)` (`trial`)<br>Clicar em **`Cadastrar Loja e Sincronizar WhatsApp`**.<br>*Se houver 2º número autorizado:* clicar em **`+ Sócio/WhatsApp`** no card da loja criada e adicionar nome + telefone (o sistema sincroniza `WHATSAPP_ALLOWED_USERS` automaticamente). | Card da loja exibido com badge `TRIAL (14d restantes)` e até `2` números listados em `users-list`. |
| **`7–10 min`** | **Validação Read-Only** | No card da loja, clicar em **`Testar Conexão`** (`POST /api/stores/{id}/test`).<br>Confirmar retorno positivo com contagem real de `products` e `debts`.<br>*Plano de contingência (se falhar):*<br>• Erro de login → checar e-mail/senha na hora com o dono.<br>• `0 produtos` com custo ou `0 fiados` → verificar se o cadastro do Nextar está vazio; se confirmado "cadastro morto", encerrar educadamente (Sinal 🔴 #1) e não forçar piloto. | `Testar Conexão` retorna `ok: true` com produtos e/ou fiados reais > 0. |
| **`10–13 min`** | **1º Raio-X Real no WhatsApp** | *(Somente após aprovação do Board para contato externo)*<br>Clicar em **`Enviar Resumo Agora`** (`POST /api/stores/{id}/dispatch`) no card da loja.<br>Conferir na tabela **`Últimos Disparos Diários`** do painel se o registro apareceu com `status = ok`.<br>Enviar a **Mensagem D0** (Seção 2.1) e pedir ao dono para mandar **1 pergunta teste** (ex.: *"quanto tá a margem da cerveja tal?"* ou *"quem tá devendo no fiado?"*) para validar o canal bidirecional. | Log `status = ok` no painel + print/confirmação do dono de que recebeu o Raio-X e a resposta da pergunta teste. |
| **`13–15 min`** | **Trava D7, D14 & Tracker** | Com o dono ainda na conversa:<br>1. Confirmar dia e horário exatos do **Check-in D7** (`D0 + 7 dias`) e avisar da revisão de **Conversão D14** (`D0 + 14 dias`).<br>2. Preencher todas as colunas de D0 em `docs/ops/tracker-pilotos-d0-d14.csv` (incluindo `d0_em_menos_24h = Sim`). | Check-in D7 na agenda + linha do piloto atualizada no CSV. |

> **Nota Operacional sobre o Painel Admin (`src/nex_alerts/admin_web.py`):** enquanto a interface administrativa exibe o rótulo legado `R$ 67` no seletor/botão de ativação paga e no cálculo visual do KPI MRR, **não use esse valor com o cliente**. O valor comercial oficial registrado no tracker (`valor_plano_rs` e `mrr_contratado_rs`) é **R$ 97/mês (Lote Fundador)** ou **R$ 147/mês (Tabela)**.

### Checklist Rápido de Saída do D0 (Gate para Liberar a Loja)
- [ ] Conexão `nex_web` validada em modo **100% somente-leitura** (`Testar Conexão` OK).
- [ ] Meta de margem (`%`), Chave PIX e **1 ou 2 números autorizados** salvos e sincronizados.
- [ ] **1º Raio-X real entregue** no WhatsApp (`Últimos Disparos Diários` = `ok`) em **< 24h** do `"OK"`.
- [ ] Lojista testou **≥ 1 consulta** no WhatsApp e recebeu resposta certa.
- [ ] **Check-in D7** agendado na agenda + `tracker-pilotos-d0-d14.csv` atualizado.

---

## 2. Roteiros Prontos de WhatsApp (Zero Buzzwords + Números do `BID → PIC`)

> **Instrução de uso:** Substitua apenas os campos entre `[colchetes]` pelos dados reais da ficha `BID → PIC` e do 1º Raio-X da loja. Nunca envie mensagem externa real sem autorização explícita do Board.

---

### 2.1 Mensagem Pós-Ativação D0 (Entrega do 1º Raio-X)

```text
*[Nome do Dono]*, tudo plugado em modo *100% somente-leitura* aqui na *[Nome da Loja]* (sem mexer em nada no seu Nextar)! ✅

Acabei de mandar o seu *1º Raio-X do Caixa* aí em cima. Olha o que já apareceu logo na primeira leitura:
• *[X] produtos* rodando abaixo da sua meta de *[30]%* de margem (com o preço sugerido arredondado)
• *[Y] itens* perto de zerar na prateleira
• *R$ [Valor Fiado Raio-X]* em fiado vencido (+30 dias), com as mensagens e sua Chave PIX (*[Chave PIX]*) prontinhas pra encaminhar

*(Lembrando do que você me contou na conversa: você estimava ~R$ [custo_inacao_m1_bid_rs] de dinheiro escapando no mês — agora você já tem a lista exata na mão).*

Faz um teste rápido agora aqui no chat: me pergunta o estoque ou a margem de *1 bebida ou item de giro* da loja pra você ver como funciona no dia a dia.

Amanhã às *08h00* chega o próximo resumo automático. Nosso *Check-in de Calibragem do Dia 7* já ficou marcado pra *[Dia da Semana, DD/MM]* às *[HH:MM]* — combinado?
```

---

### 2.2 Roteiro Completo — Check-in Dia 7 (15 min | Meta L3 & Preparo G3)

**Objetivo do D7:**
1. Garantir que a loja está recebendo o resumo das `08h00` sem falhas e usando o WhatsApp na semana (**meta L3 ≥ 80%–85%**).
2. Confrontar os números estimados no **`BID → PIC`** com o que o *Fala, Caixa!* achou de verdade no Nextar.
3. Calibrar sensibilidade/margem (se houver ruído na lista) **sem abrir exceção de escopo**.
4. Garantir execução prática na Semana 2 (≥ 3 preços reajustados + ≥ 1–3 cobranças PIX enviadas) para chegar no Dia 14 com **Proof-of-Value ≥ 3×** comprovado.

#### Passo 1 — Mensagem de Abertura no WhatsApp (Manhã do Dia 7)
```text
Bom dia, *[Nome do Dono]*! Hoje fechamos os primeiros *7 dias* do *Fala, Caixa!* na *[Nome da Loja]*.

Antes da nossa conversa rápida de 15 min hoje às *[HH:MM]*, me confirma só 2 coisas:
1️⃣ O resumo das *08h00* chegou certinho todo dia pra você *[e pro Nome do Sócio, se houver 2º número]*?
2️⃣ Já deu tempo de usar a lista pra corrigir algum preço ou encaminhar alguma cobrança no PIX?
```

#### Passo 2 — Roteiro da Conversa / Áudio de Calibragem (15 min)

| Bloco | Tempo | Perguntas Exatas (Usando a Ficha `BID → PIC`) | O Que Registrar no Tracker (`D7`) |
| :--- | :---: | :--- | :--- |
| **1. Uso & Saúde L3** | `0–3 min` | *"Você e o [Sócio] estão olhando o resumo às 8h ou consultando no balcão? Teve algum dia em que não chegou ou ficou longo demais?"* | `entregas_08h_ok/total`, `uso_ativo_semanal_l3` (`Sim`/`Parcial`/`Nao`). |
| **2. Confronto `BID → PIC`** | `3–8 min` | *"Na nossa primeira conversa, você estimou que perdia cerca de **R$ [gap_margem_bid_rs]/mês** em margem e tinha **R$ [fiado_vencido_bid_rs]** parados no fiado (+30d), somando **R$ [custo_inacao_m1_bid_rs]** no mês. Pelo que apareceu no Nextar nesta semana, o que já deu pra corrigir e quanto desse fiado já entrou ou foi negociado?"* | `acoes_executadas_d7` e primeira prévia de `R$` recuperado/protegido. |
| **3. Calibragem (Sem Scope Creep)** | `8–12 min` | *"Tem algum grupo de produto que você aceita trabalhar com margem menor (ex.: cerveja/cigarro a 20%–25% e mercearia a 30%) pra lista das 8h ficar ainda mais limpa?"*<br>*(Se pedir algo fora do escopo — alterar preço no PDV, disparar pro cliente — aplicar recusa elegante de `FAL-10` e anotar no backlog).* | `calibragem_margem_feita` (ex.: `Ajustado de 30% para 25%` ou `Mantido 30%`). |
| **4. Compromisso Semana 2** | `12–15 min` | *"Pra gente fechar os 14 dias com folga naquela conta de pagar o plano 3× já no teste: quais **3 bebidas/itens** você reajusta hoje na gôndola e quais **1 a 3 clientes do fiado** você encaminha a mensagem PIX ainda hoje?"* | Anotar os compromissos + confirmar horário da conversa de **Conversão D14**. |

#### Passo 3 — Mensagem Pós-Check-in D7 (Resumo do Combinado no WhatsApp)
```text
Show, *[Nome do Dono]*! Obrigado pelos 15 min de hoje. Deixei anotado o nosso combinado pra segunda semana:

• *Calibragem:* *[meta de margem ajustada para X% / mantida em 30%]*
• *Já destravado até aqui:* *[X preços ajustados / R$ Y em fiado cobrado ou negociado]*
• *Foco dos próximos 6 dias:* corrigir *[3 itens combinados]* no caixa e encaminhar o PIX pro *[Nome do devedor prioridade / 1–3 fiados]*

Na próxima *[Dia da Semana, DD/MM]* fechamos os 14 dias de teste fazendo a conta exata de quanto dinheiro ficou no caixa da *[Nome da Loja]*. Qualquer dúvida no balcão, é só perguntar direto aqui!
```

---

### 2.3 Roteiros Prontos — Conversão Dia 14 & *Proof-of-Value* (`G1` / `G3`)

**Preparação obrigatória antes de enviar (2 minutos):**
1. Levantar no `tracker-pilotos-d0-d14.csv`:
   - `fiado_recuperado_d14_rs` (PIX efetivamente recebido ou acordo confirmado);
   - `margem_protegida_d14_rs` (estimativa conservadora com o dono: `Δ preço × giro mensal` dos itens reajustados);
   - `ruptura_evitada_d14_rs` (vendas preservadas ao repor campeão de giro antes de zerar).
2. Somar **`valor_comprovado_total_rs`** e comparar com a barra da **Garantia "Se Paga 3× no 1º Mês"**:
   - **Lote Fundador (`R$ 97/mês`):** barra 3× = **`R$ 291`**.
   - **Plano Tabela (`R$ 147/mês`):** barra 3× = **`R$ 441`**.

---

#### Cenário A — Valor Comprovado `≥ 3×` (`≥ R$ 291` no Fundador) → Fechamento Direto (`G1`)

```text
Bom dia, *[Nome do Dono]*! Hoje fechamos os *14 dias grátis* do *Fala, Caixa!* na *[Nome da Loja]*.

Olha a conta limpa do que os dados do seu Nextar mostraram nessas duas semanas (comparado com aqueles *R$ [custo_inacao_m1_bid_rs]/mês* que você estimava estar perdendo antes de começar):

• *Fiado recuperado/encaminhado no PIX:* *R$ [fiado_recuperado_d14_rs]*
• *Margem protegida na gôndola ([Qtd] itens corrigidos):* ~*R$ [margem_protegida_d14_rs]/mês*
• *Rupturas evitadas:* ~*R$ [ruptura_evitada_d14_rs]/mês*
👉 *Total comprovado/mapeado na loja:* *R$ [valor_comprovado_total_rs]* *(isso dá *[multiplo_retorno_mensalidade]×* a mensalidade!)*

Como a *[Nome da Loja]* entrou entre as *10 primeiras lojas*, ela tem direito à vaga do *Lote Fundador por R$ 97/mês* (preço travado por 12 meses — a tabela normal é *R$ 147/mês*), *sem fidelidade* e com a *Garantia "Se Paga 3× no 1º Mês"*: se em qualquer mês você não enxergar retorno claro, cancela com uma mensagem aqui mesmo.

Posso manter seu resumo das 08h00 e as consultas 24h ativos sem interrupção? Se der o *"OK, pode ativar"*, já te mando a chave/link da mensalidade de *R$ 97* pra liberar o ciclo mensal.
```

##### Mensagem de Seguimento Imediata (Após o "OK, pode ativar" — Coleta de Caso Real `G3`)
```text
Fechado, *[Nome do Dono]*! Seja muito bem-vindo oficialmente ao *Lote Fundador do Fala, Caixa!* 🎉 Seu acesso segue rodando normal amanhã às 08h00.

Segue o dado pra ativação do mês 1 (*R$ 97,00*): *[Chave PIX / Link de Pagamento aprovado pelo Board]*. Assim que confirmar, me avisa aqui.

Aproveitando: posso usar esses números reais da *[Nome da Loja]* (*R$ [valor_comprovado_total_rs]* recuperados/protegidos em 14 dias — *sem expor nenhum nome de cliente seu, claro*) como referência de resultado pra outros donos de loja que usam Nextar?
```

---

#### Cenário B — Valor Mapeado no Nextar `≥ 3×`, mas Lojista Ainda Não Executou na Prática

```text
Bom dia, *[Nome do Dono]*! Hoje fechamos os 14 dias de teste da *[Nome da Loja]*.

Vi aqui que o *Fala, Caixa!* já deixou separado pra você *R$ [Valor Mapeado no Raio-X]* entre itens abaixo de *[meta_margem_pct]%* e o fiado vencido (+30d), mas sei que na correria do balcão ainda não deu tempo de aplicar tudo.

Só pra não deixar esses *R$ [custo_inacao_m1_bid_rs]/mês* voltarem a vazar: você consegue manter a vaga do *Lote Fundador por R$ 97/mês* (ao invés de R$ 147) e continuar protegido pela *Garantia "Se Paga 3× no 1º Mês"* — se nos primeiros 30 dias pagos não virar pelo menos *R$ 291* no seu caixa, eu devolvo 100% do valor na hora, sem burocracia.

Quer que a gente faça um pente-fino rápido de 10 min hoje nos *3 itens que mais dão retorno* pra já pagar o mês antes de confirmar?
```

---

#### Cenário C — Objeção de Preço ("Tá caro") ou Encerramento Honesto (`Valor < 3×` / Sem Aderência)

**Se disser *"R$ 97 tá pesado agora"* (sem pedir cancelamento definitivo):**
```text
Entendo totalmente o cuidado com o caixa, *[Nome do Dono]*. Só colocando na ponta do lápis: *R$ 97/mês* dá *R$ 3,23 por dia*. 

No diagnóstico que fizemos juntos, só *[1 fiado de R$ 100 do Nextar OU reajustar 3 bebidas que estavam com margem baixa]* já paga o mês inteiro e deixa sobra no seu bolso. E como não tem fidelidade nem multa, se no fim do primeiro mês pago você achar que não se pagou 3× (*R$ 291*), a gente devolve os R$ 97.

Faz sentido seguir no Lote Fundador de *R$ 97* pra não perder os avisos das 08h00?
```

**Se não houve aderência ou valor real ficou abaixo da Garantia 3× (Encerramento Limpo):**
```text
Combinado, *[Nome do Dono]*! Vou pausar os envios da *[Nome da Loja]* a partir de hoje pra não te atrapalhar — e como prometido, não tem cobrança nem burocracia nenhuma.

Se não for incômodo, pra eu melhorar o serviço: o que faltou nesses 14 dias pra valer os R$ 97/mês aí na sua rotina?

Obrigado pela confiança no teste e boas vendas aí na loja!
```

---

## 3. Tracker Operacional de Pilotos (`docs/ops/tracker-pilotos-d0-d14.csv`)

O arquivo **`docs/ops/tracker-pilotos-d0-d14.csv`** é a fonte única de verdade entre Discovery (`L2`), Onboarding (`L3`), Check-in (`D7`), Conversão (`G1`) e *Proof-of-Value* (`G3`).

### 3.1 Mapa de Conexão com o Painel Semanal do CEO (`FAL-6`)

| Bloco no Tracker CSV | Colunas Principais | Métrica CEO Alimentada | Regra de Ouro |
| :--- | :--- | :---: | :--- |
| **Identificação & Discovery (`BID → PIC`)** | `pilot_id`, `store_id_db`, `loja`, `decisor_eb`, `semaforo_meddpicc`, `gap_margem_bid_rs`, `gap_ruptura_bid_rs`, `fiado_vencido_bid_rs`, `custo_inacao_m1_bid_rs`, `rec_exec_enviada_2h` | **L2** | Copiar os valores exatos da ficha `BID → PIC` (`FAL-4` / `FAL-10`). Nunca inventar número. |
| **Ativação D0 (< 24h)** | `data_ok_cliente`, `data_d0`, `d0_em_menos_24h`, `meta_margem_pct`, `chave_pix_ok`, `qtd_numeros_autorizados`, `teste_conexao_readonly_ok`, `primeiro_raiox_entregue_ok` | **L3** | Só conta como piloto ativo quando `teste_conexao_readonly_ok = Sim` e `primeiro_raiox_entregue_ok = Sim`. |
| **Operação Semanal (D1–D14)** | `entregas_08h_ok`, `entregas_08h_total`, `taxa_entrega_08h_pct`, `consultas_wa_14d`, `uso_ativo_semanal_l3` | **L3** | Meta: **≥ 80%–85%** com entrega 08h normalizada e uso ativo semanal. Se cair, agir em 24h. |
| **Check-in D7** | `data_d7_prevista`, `data_d7_realizada`, `status_d7`, `calibragem_margem_feita`, `acoes_executadas_d7` | **L3 / G3** | Sempre levar os números `BID → PIC` para a conversa do D7. |
| **Conversão D14 & PoV** | `fiado_recuperado_d14_rs`, `margem_protegida_d14_rs`, `ruptura_evitada_d14_rs`, `valor_comprovado_total_rs`, `multiplo_retorno_mensalidade`, `garantia_3x_atingida`, `decisao_d14_g1`, `mrr_contratado_rs`, `autorizou_prova_social_g3`, `pedido_fora_escopo_backlog` | **G1 & G3** | Meta G1: 5 pilotos → 2–3 pagantes (Dias 1–30). Meta G3: retorno ≥ **3×** e ≥ 2 casos reais em R$ para Growth (`L1`). |

### 3.2 Exemplo Preenchido de Referência (Modelo Fictício *Boa Vista* — Não Inserido no CSV Limpo)

| Campo | Valor de Exemplo (Referência para Preenchimento) |
| :--- | :--- |
| `pilot_id` / `store_id_db` | `PILOTO-01` \| `2` |
| `loja` / `segmento` / `cidade_uf` | `Conveniencia & Bebidas Boa Vista` \| `Conveniencia/Bebidas` \| `Natal - RN` |
| `decisor_eb` / `lote_oferta` / `valor_plano_rs` | `Carlos Eduardo` \| `Lote Fundador` \| `97` |
| `semaforo_meddpicc` / `rec_exec_enviada_2h` | `Verde` \| `Sim` |
| `gap_margem_bid_rs` / `gap_ruptura_bid_rs` / `fiado_vencido_bid_rs` / `custo_inacao_m1_bid_rs` | `900` \| `550` \| `1260` \| `1830` |
| `data_d0` / `d0_em_menos_24h` / `meta_margem_pct` / `qtd_numeros_autorizados` | `2026-12-15` \| `Sim` \| `30` \| `2` |
| `entregas_08h_ok` / `entregas_08h_total` / `taxa_entrega_08h_pct` / `uso_ativo_semanal_l3` | `14` \| `14` \| `100%` \| `Sim` |
| `status_d7` / `calibragem_margem_feita` / `acoes_executadas_d7` | `Realizado` \| `Ajustado bebidas 25% / geral 30%` \| `5 precos reajustados + 2 cobrancas PIX enviadas` |
| `fiado_recuperado_d14_rs` / `margem_protegida_d14_rs` / `ruptura_evitada_d14_rs` | `420` \| `380` \| `150` |
| `valor_comprovado_total_rs` / `multiplo_retorno_mensalidade` / `garantia_3x_atingida` | `950` \| `9.8x` \| `Sim` |
| `decisao_d14_g1` / `mrr_contratado_rs` / `autorizou_prova_social_g3` | `Convertido Pago (Lote Fundador)` \| `97` \| `Sim (anonimo)` |

---

## 4. Ritual Semanal de Sexta-Feira (Alimentando CEO + Growth)

1. **Toda sexta-feira antes da revisão semanal do CEO (20 min):**
   - Atualizar `entregas_08h_ok/total` e `uso_ativo_semanal_l3` para todos os pilotos ativos (checar `Últimos Disparos Diários` no Painel Admin).
   - Se `L3 < 80%` (falha de entrega 08h ou lojista ficou > 4 dias sem abrir/perguntar): acionar **Engenharia** imediatamente se for bug/entrega ou mandar toque curto no WhatsApp se for falta de uso.
2. **Alavanca para Growth (`L1`):**
   - Todo piloto com `autorizou_prova_social_g3 = Sim` e `garantia_3x_atingida = Sim` vira **1 prova social real em R$** para as mensagens *Gap Prospecting* da semana seguinte (sem expor dados sensíveis nem nomes de clientes devedores).
3. **Auditoria *Zero Scope Creep*:**
   - Qualquer entrada nova em `pedido_fora_escopo_backlog` deve ser copiada para a tabela de backlog futuro de `FAL-10` (`protocolo-zero-scope-creep-backlog`) para avaliação exclusiva pós-15 pagantes.
