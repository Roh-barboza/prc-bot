import telebot
import re

BOT_TOKEN = "7953557749:AAG_ulbk05ozqaKLBADBtdxxJV1N6tdrR_o"
bot = telebot.TeleBot(BOT_TOKEN)

class PRCValidator:
    def __init__(self, banca=20.0):
        self.banca = banca
        self.historico = []
    
    def validar_sinal(self, texto):
        try:
            texto_upper = texto.upper()
            par_match = re.search(r'([A-Z]{3,10})USDT', texto_upper)
            par = par_match.group(0) if par_match else "DESCONHECIDO"
            
            entrada_match = re.search(r'ENTRADA[:\s]*\$?(\d+\.?\d*)', texto_upper)
            entrada = float(entrada_match.group(1)) if entrada_match else None
            
            tp_match = re.search(r'TP[:\s]*\$?(\d+\.?\d*)', texto_upper)
            tp = float(tp_match.group(1)) if tp_match else None
            
            sl_match = re.search(r'SL[:\s]*\$?(\d+\.?\d*)', texto_upper)
            sl = float(sl_match.group(1)) if sl_match else None
            
            if not all([entrada, tp, sl]):
                return "❌ Preciso de Entrada, TP e SL"
            
            if 'LONG' in texto_upper:
                direcao, emoji = 'LONG', '🟢'
            elif 'SHORT' in texto_upper:
                direcao, emoji = 'SHORT', '🔴'
            else:
                return "❌ Indique LONG ou SHORT"
            
            if direcao == "LONG":
                risco_perc = ((entrada - sl) / entrada) * 100
                recompensa_perc = ((tp - entrada) / entrada) * 100
            else:
                risco_perc = ((sl - entrada) / entrada) * 100
                recompensa_perc = ((entrada - tp) / entrada) * 100
            
            rr_ratio = recompensa_perc / risco_perc if risco_perc > 0 else 0
            alav_match = re.search(r'(\d+)X', texto_upper)
            alavancagem = float(alav_match.group(1)) if alav_match else 25
            
            risco_max = self.banca * 0.01
            perda_posicao = risco_perc * alavancagem
            margem_ideal = risco_max / (perda_posicao / 100) if perda_posicao > 0 else 0
            lucro_potencial = margem_ideal * (recompensa_perc * alavancagem / 100)
            
            rr_valido = rr_ratio >= 1.5
            self.historico.append({'par': par, 'valido': rr_valido})
            
            resposta = f"""🎯 *{par} {direcao}*

📊 *DADOS:*
Entrada: ${entrada:,.2f}
TP: ${tp:,.2f}
SL: ${sl:,.2f}
Alavancagem: {alavancagem:.0f}x

📈 *R:R: {rr_ratio:.2f}:1* {'✅' if rr_valido else '❌'}

💰 *GESTÃO:*
Banca: ${self.banca:.2f}
Margem: ${margem_ideal:.2f}
Lucro potencial: ${lucro_potencial:.2f}
Risco: ${risco_max:.2f}

"""
            if rr_valido:
                resposta += "✅ *VÁLIDO - PODE EXECUTAR*"
            else:
                resposta += f"❌ *NÃO OPERAR* (R:R < 1.5:1)"
            
            return resposta
        except Exception as e:
            return f"❌ Erro: {str(e)}"

validador = PRCValidator()

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, """🎯 *PRC Trading Validator*

Envie sinais e receba validação automática!

*Comandos:*
/banca 20 - Atualizar banca
/stats - Estatísticas

✅ R:R mínimo: 1.5:1
✅ Risco: 1% por trade""", parse_mode='Markdown')

@bot.message_handler(commands=['banca'])
def atualizar_banca(message):
    try:
        nova_banca = float(message.text.split()[1])
        validador.banca = nova_banca
        bot.reply_to(message, f"✅ Banca: ${nova_banca:.2f}")
    except:
        bot.reply_to(message, "❌ Use: /banca 20")

@bot.message_handler(commands=['stats'])
def stats(message):
    if not validador.historico:
        bot.reply_to(message, "📊 Nenhum sinal ainda")
        return
    
    total = len(validador.historico)
    validos = sum(1 for t in validador.historico if t['valido'])
    taxa = (validos/total)*100 if total > 0 else 0
    
    bot.reply_to(message, f"""📊 *STATS*

Total: {total}
✅ Válidos: {validos} ({taxa:.1f}%)
❌ Inválidos: {total-validos}
💰 Banca: ${validador.banca:.2f}""", parse_mode='Markdown')

@bot.message_handler(func=lambda m: True)
def validar(message):
    resultado = validador.validar_sinal(message.text)
    bot.reply_to(message, resultado, parse_mode='Markdown')

print("🤖 Bot PRC online!")
bot.infinity_polling()
