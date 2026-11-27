# -*- coding: UTF-8 -*-
"""Jogo Farkle acessível em português para NVDA."""
import os, random, wx, wx.adv, ui, gui
from globalPluginHandler import GlobalPlugin as NvdaGlobalPlugin

HELP = """Como jogar Farkle

O objetivo é alcançar a pontuação mínima para vencer, definida nas configurações. Em cada rodada, lance os seis dados. Selecione pelo menos um dado pontuável e confirme com Enter. Depois, escolha lançar os dados restantes ou guardar os pontos.

Um 1 vale 10 pontos e um 5 vale 5 pontos. Três uns valem 75 pontos; as outras trincas valem dez vezes o número dos dados. Cada dado igual adicional à trinca soma 100 pontos. Uma escala de cinco dados consecutivos vale 100 pontos, uma escala de seis vale 200 e três pares valem 150 pontos.

Se a combinação selecionada não pontuar, ocorre Farkle: você perde os pontos acumulados naquela rodada e a vez termina. Quando os pontos da rodada atingirem o mínimo configurado, a opção Guardar pontos fica disponível. O primeiro jogador a alcançar a meta vence. Use Adicionar bot na tela inicial para incluir até quatro adversários aleatórios.

Teclas usadas durante o jogo

Seta para cima e seta para baixo: percorrem as opções de lançar dados, combinações e guardar pontos.
Enter: escolhe a opção selecionada, como lançar dados, marcar uma combinação ou guardar pontos.
Barra de espaço: anuncia as pontuações da partida.
Tab: move o foco entre a lista do jogo e o botão Encerrar partida.
Enter no botão Encerrar partida: abre a confirmação para encerrar. Escolha Sim ou Não.

Na tela inicial, use Tab ou as setas para cima e para baixo para percorrer as opções. Pressione Enter para abrir a opção selecionada."""

BOT_NAMES = [
    "Anderson", "Dragão", "Fênix", "Cometa", "Trovão", "Pixel",
    "Robô", "Furacão", "Fantasma", "Vulcão", "Relâmpago", "Tubarão",
]
PLAYER_LOSS_MESSAGES = [
    "Ah, que pena! Você perdeu {points} pontos nesta jogada.",
    "Farkle! Seus {points} pontos da rodada foram perdidos.",
    "Que azar! {points} pontos se foram nesta jogada.",
    "Não foi dessa vez. Você perdeu {points} pontos.",
    "Os dados não combinaram. Você perdeu {points} pontos.",
]
BOT_LOSS_MESSAGES = [
    "Ah, que pena! {name} perdeu {points} pontos nesta jogada.",
    "Farkle! Os {points} pontos de {name} foram perdidos.",
    "Que azar para {name}. {points} pontos se foram.",
    "Não foi dessa vez para {name}; perdeu {points} pontos.",
    "Os dados não combinaram para {name}. A rodada perdeu {points} pontos.",
]
_currentSound = None


def sound(name):
    global _currentSound
    path = os.path.join(os.path.dirname(__file__), "sounds", name)
    try:
        if os.path.isfile(path):
            _currentSound = wx.adv.Sound(path)
            _currentSound.Play(wx.adv.SOUND_ASYNC)
        else:
            wx.Bell()
    except Exception:
        wx.Bell()


def isNvdaModifierGesture(evt):
    """Do not consume keystrokes while an NVDA modifier key is held."""
    if evt.ControlDown() or evt.AltDown() or evt.MetaDown():
        return True
    for keyName in ("WXK_INSERT", "WXK_CAPITAL", "WXK_NUMPAD0"):
        keyCode=getattr(wx,keyName,None)
        if keyCode is not None:
            try:
                if wx.GetKeyState(keyCode):
                    return True
            except Exception:
                pass
    return False


def rollDice(count):
    """Rolls all faces, with lower numbers appearing more often."""
    return random.choices((1, 2, 3, 4, 5, 6), weights=(25, 20, 18, 15, 15, 7), k=count)


def ask(parent, message, title):
    dlg = wx.MessageDialog(parent, message, title,
                           wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION)
    dlg.SetYesNoLabels("Sim", "Não")
    result = dlg.ShowModal() == wx.ID_YES
    dlg.Destroy()
    return result


def score(dice):
    """Returns the classic Farkle value for one complete scoring combination."""
    if len(dice) == 6 and sorted(dice) == [1, 2, 3, 4, 5, 6]: return 200
    counts = [dice.count(n) for n in range(1, 7)]
    if len(dice) == 6 and sorted(counts) == [0, 0, 0, 2, 2, 2]: return 150
    if len(dice) == 5 and (sorted(dice) == [1,2,3,4,5] or sorted(dice) == [2,3,4,5,6]): return 100
    if len(dice) == 1 and dice[0] in (1, 5): return 10 if dice[0] == 1 else 5
    if len(set(dice)) == 1 and len(dice) in (3, 4, 5, 6):
        base = 75 if dice[0] == 1 else dice[0] * 10
        return base + 100 * (len(dice) - 3)
    return 0


class GlobalPlugin(NvdaGlobalPlugin):
    def __init__(self):
        super().__init__()
        self.dialog = None
        self.item = gui.mainFrame.sysTrayIcon.toolsMenu.Append(wx.ID_ANY, "Jogar Farkle")
        gui.mainFrame.sysTrayIcon.Bind(wx.EVT_MENU, self.open, self.item)

    def terminate(self):
        gui.mainFrame.sysTrayIcon.toolsMenu.Remove(self.item)
        if self.dialog:
            self.dialog.Destroy()
            self.dialog = None
        super().terminate()

    def open(self, evt):
        if self.dialog:
            try:
                if self.dialog.IsShown():
                    self.dialog.Raise()
                    return
            except RuntimeError:
                self.dialog = None
        dlg = Main(gui.mainFrame)
        self.dialog = dlg
        dlg.Bind(wx.EVT_WINDOW_DESTROY, self.onDialogDestroyed)
        dlg.Show()

    def onDialogDestroyed(self, evt):
        if evt.GetEventObject() is self.dialog:
            self.dialog = None
        evt.Skip()


class Main(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title="Jogar Farkle", size=(480, 390))
        self.settings = {"bank": 50, "minimum": 30, "target": 1000}
        self.botNames = []
        self.game = None
        panel = wx.Panel(self); s = wx.BoxSizer(wx.VERTICAL)
        s.Add(wx.StaticText(panel, label="Olá! Bem-vindo ao Farkle."), 0, wx.ALL, 12)
        navigationText="Use Tab ou as setas para cima e para baixo para navegar entre as opções."
        s.Add(wx.StaticText(panel, label=navigationText), 0, wx.LEFT|wx.RIGHT|wx.BOTTOM, 10)
        self.help = wx.Button(panel, label="Como jogar Farkle")
        self.config = wx.Button(panel, label="Configurações do jogo")
        self.start = wx.Button(panel, label="Iniciar jogo")
        self.addBot = wx.Button(panel, label="Adicionar bot")
        self.removeBot = wx.Button(panel, label="Remover bot")
        self.sounds = wx.Button(panel, label="Conhecer sons do jogo")
        self.exit = wx.Button(panel, label="Sair do jogo")
        self.mainButtons=(self.help, self.config, self.start, self.addBot, self.removeBot, self.sounds, self.exit)
        for b in self.mainButtons: s.Add(b, 0, wx.EXPAND|wx.ALL, 7)
        panel.SetSizer(s)
        self.help.Bind(wx.EVT_BUTTON, self.onHelp); self.config.Bind(wx.EVT_BUTTON, self.onConfig)
        self.start.Bind(wx.EVT_BUTTON, self.onStart); self.addBot.Bind(wx.EVT_BUTTON, self.onAddBot)
        self.removeBot.Bind(wx.EVT_BUTTON, self.onRemoveBot)
        self.sounds.Bind(wx.EVT_BUTTON, self.onSounds); self.exit.Bind(wx.EVT_BUTTON, self.onExit)
        for button in self.mainButtons: button.Bind(wx.EVT_KEY_DOWN, self.onMainKey)
        self.CentreOnParent(); wx.CallAfter(ui.message, "Olá! Bem-vindo ao Farkle. "+navigationText); wx.CallAfter(self.help.SetFocus)

    def onMainKey(self, evt):
        if isNvdaModifierGesture(evt):
            evt.Skip()
            return
        key=evt.GetKeyCode()
        if key in (wx.WXK_UP,wx.WXK_DOWN):
            current=wx.Window.FindFocus()
            try: index=self.mainButtons.index(current)
            except ValueError:
                evt.Skip()
                return
            step=-1 if key==wx.WXK_UP else 1
            self.mainButtons[(index+step)%len(self.mainButtons)].SetFocus()
        else:
            evt.Skip()

    def onHelp(self, evt):
        d = Help(self); d.ShowModal(); d.Destroy()

    def onConfig(self, evt):
        d = Config(self, self.settings)
        if d.ShowModal() == wx.ID_OK: self.settings = d.values()
        d.Destroy()

    def onStart(self, evt):
        if not self.botNames:
            ui.message("Por favor, adicione um bot para poder jogar.")
            return
        if self.game:
            try:
                if self.game.IsShown():
                    self.game.Raise()
                    return
            except RuntimeError:
                self.game = None
        self.game = Game(self, self.settings, self.botNames)
        self.game.Bind(wx.EVT_WINDOW_DESTROY, self.onGameDestroyed)
        self.game.Show()

    def onGameDestroyed(self, evt):
        if evt.GetEventObject() is self.game:
            self.game = None
        evt.Skip()

    def onSounds(self, evt):
        d = Sounds(self); d.ShowModal(); d.Destroy()

    def onAddBot(self, evt):
        available = [name for name in BOT_NAMES[1:] if name not in self.botNames]
        if len(self.botNames) >= 4 or not available:
            ui.message("Você já adicionou quatro bots.")
            return
        name = "Anderson" if not self.botNames else random.choice(available)
        self.botNames.append(name)
        ui.message("Bot %s adicionado. Total de bots: %d de 4." % (name, len(self.botNames)))
        self.addBot.SetLabel("Adicionar bot (%d de 4)" % len(self.botNames))

    def onRemoveBot(self, evt):
        if not self.botNames:
            ui.message("Não há bots para remover.")
            return
        name = self.botNames.pop()
        self.addBot.SetLabel("Adicionar bot (%d de 4)" % len(self.botNames))
        ui.message("Bot %s removido. Restam %d de 4." % (name, len(self.botNames)))

    def onExit(self, evt):
        if ask(self, "Tem certeza que deseja sair do jogo?", "Sair do jogo"):
            ui.message("Até a próxima!")
            self.Destroy()


class Help(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title="Como jogar Farkle", size=(540, 420))
        p = wx.Panel(self); s = wx.BoxSizer(wx.VERTICAL)
        self.text = wx.TextCtrl(p, value=HELP, style=wx.TE_MULTILINE|wx.TE_READONLY|wx.TE_RICH2)
        s.Add(self.text, 1, wx.EXPAND|wx.ALL, 10)
        close = wx.Button(p, wx.ID_OK, "Fechar ajuda"); s.Add(close, 0, wx.ALIGN_RIGHT|wx.ALL, 10)
        p.SetSizer(s); self.CentreOnParent(); wx.CallAfter(self.text.SetFocus); wx.CallAfter(ui.message, HELP)


class Sounds(wx.Dialog):
    SOUND_ITEMS = [
        ("Vitória: toca quando você vence a partida.", "Partida vencida.wav"),
        ("Derrota: toca quando você perde a partida.", "Derrota de jogo.wav"),
        ("Lançamento: toca quando os dados são lançados.", "dados.wav"),
        ("Foco dos dados: toca ao chegar ao último dado com a seta para baixo, se Guardar pontos não estiver disponível.", "foco de dados.wav"),
        ("Foco: acompanha o aviso de quantos dados lançar.", "foco.wav"),
        ("Combinação: toca quando você marca pontos com os dados.", "jogada combinada.wav"),
        ("Pontos guardados: toca quando você guarda seus pontos.", "mais pontos.wav"),
        ("Pontos perdidos: toca quando você perde os pontos da rodada.", "perda de pontos.wav"),
    ]

    def __init__(self, parent):
        super().__init__(parent, title="Conhecer sons do jogo", size=(590, 430))
        p = wx.Panel(self); s = wx.BoxSizer(wx.VERTICAL)
        instruction = "Olá! Aqui você vai conhecer os sons do jogo. Pressione Tab para ir à lista de sons e Enter para ouvir."
        self.instruction = wx.TextCtrl(p, value=instruction, style=wx.TE_READONLY|wx.TE_MULTILINE)
        s.Add(self.instruction, 0, wx.EXPAND|wx.ALL, 10)
        self.items = wx.ListBox(p, choices=[description for description,filename in self.SOUND_ITEMS], style=wx.LB_SINGLE)
        s.Add(self.items, 1, wx.EXPAND|wx.LEFT|wx.RIGHT|wx.BOTTOM, 10)
        close = wx.Button(p, wx.ID_OK, "Fechar")
        s.Add(close, 0, wx.ALIGN_RIGHT|wx.ALL, 10)
        p.SetSizer(s); self.Bind(wx.EVT_CHAR_HOOK, self.onKey)
        self.items.Bind(wx.EVT_LISTBOX_DCLICK, self.onPlay)
        close.Bind(wx.EVT_BUTTON, lambda evt: self.EndModal(wx.ID_OK))
        self.CentreOnParent()
        wx.CallAfter(self.instruction.SetFocus)
        wx.CallAfter(ui.message, instruction)

    def onKey(self, evt):
        if isNvdaModifierGesture(evt):
            evt.Skip()
            return
        if evt.GetKeyCode() in (wx.WXK_RETURN, getattr(wx,"WXK_NUMPAD_ENTER",wx.WXK_RETURN)) and self.items.HasFocus():
            self.onPlay(None)
        else:
            evt.Skip()

    def onPlay(self, evt):
        index = self.items.GetSelection()
        if index >= 0:
            sound(self.SOUND_ITEMS[index][1])


class Config(wx.Dialog):
    def __init__(self, parent, vals):
        super().__init__(parent, title="Configurações do jogo", size=(490, 300))
        p = wx.Panel(self); s = wx.BoxSizer(wx.VERTICAL)
        s.Add(wx.StaticText(p, label="Nesta tela você pode fazer as configurações do jogo."), 0, wx.ALL, 10)
        self.controls = []
        for label, key, low, high in (("Pontuação para contabilizar", "bank", 1, 10000), ("Pontuação mínima para contabilizar", "minimum", 1, 10000), ("Pontuação mínima para vencer", "target", 5, 10000)):
            row = wx.BoxSizer(wx.HORIZONTAL); row.Add(wx.StaticText(p, label=label), 1, wx.ALIGN_CENTER_VERTICAL|wx.RIGHT, 8)
            c = wx.SpinCtrl(p, min=low, max=high, initial=vals[key]); self.controls.append((key,c)); row.Add(c, 0); s.Add(row, 0, wx.EXPAND|wx.ALL, 7)
        row = wx.BoxSizer(wx.HORIZONTAL); ok = wx.Button(p, wx.ID_OK, "OK"); cancel = wx.Button(p, label="Cancelar configuração do jogo")
        row.Add(ok, 0, wx.RIGHT, 8); row.Add(cancel); s.Add(row, 0, wx.ALL, 10); p.SetSizer(s)
        cancel.Bind(wx.EVT_BUTTON, self.onCancel); self.CentreOnParent()
        wx.CallAfter(ui.message, "Nesta tela você pode fazer as configurações do jogo.")

    def values(self): return {k:c.GetValue() for k,c in self.controls}

    def onCancel(self, evt):
        if ask(self, "Tem certeza que deseja cancelar a configuração do jogo?", "Cancelar configuração"):
            self.EndModal(wx.ID_CANCEL)


class Game(wx.Dialog):
    def __init__(self, parent, settings, botNames):
        style=wx.DEFAULT_DIALOG_STYLE & ~wx.CLOSE_BOX
        super().__init__(parent, title="Farkle - partida", size=(540, 440), style=style)
        self.allowClose=False
        self.gameEnded=False; self._timers=[]
        self.settings = settings.copy(); self.total = 0
        self.botNames = list(botNames); self.botScores = {name: 0 for name in self.botNames}
        self.players = ["Você"] + self.botNames; self.currentPlayer = 0
        self.turn = 0; self.dice = []; self.active = 6; self.playerTurn = True
        self.actions = []
        p=wx.Panel(self); s=wx.BoxSizer(wx.VERTICAL)
        self.points=wx.StaticText(p,label="Você: 0 | Rodada: 0"); s.Add(self.points,0,wx.ALL,10)
        self.turnLabel=wx.StaticText(p,label="É a sua vez."); s.Add(self.turnLabel,0,wx.LEFT|wx.RIGHT|wx.BOTTOM,10)
        self.status=wx.StaticText(p,label=" "); s.Add(self.status,0,wx.LEFT|wx.RIGHT|wx.BOTTOM,10)
        self.diceLabel=wx.StaticText(p,label="Dados: ainda não lançados."); s.Add(self.diceLabel,0,wx.LEFT|wx.RIGHT|wx.BOTTOM,10)
        self.list=wx.ListBox(p,choices=[],style=wx.LB_SINGLE); s.Add(self.list,1,wx.EXPAND|wx.ALL,10)
        self.endButton=wx.Button(p,label="Encerrar partida")
        s.Add(self.endButton,0,wx.EXPAND|wx.LEFT|wx.RIGHT|wx.BOTTOM,8)
        p.SetSizer(s); self.list.Bind(wx.EVT_LISTBOX_DCLICK,self.onActivate); self.list.Bind(wx.EVT_KEY_DOWN,self.onKey)
        self.Bind(wx.EVT_CHAR_HOOK,self.onDialogCharHook)
        self.endButton.Bind(wx.EVT_BUTTON,self.onEndGame); self.Bind(wx.EVT_CLOSE,self.onWindowClose)
        self.CentreOnParent(); self.refreshActions(); wx.CallAfter(self.list.SetFocus)
        wx.CallAfter(ui.message,"Jogo iniciado. É a sua vez.")

    def onDialogCharHook(self,evt):
        if isNvdaModifierGesture(evt):
            evt.Skip()
            return
        key=evt.GetKeyCode()
        enterKeys=(wx.WXK_RETURN,getattr(wx,"WXK_NUMPAD_ENTER",wx.WXK_RETURN))
        if key in enterKeys and self.list.HasFocus():
            self.onActivate(None)
        else:
            evt.Skip()

    def onKey(self,evt):
        if isNvdaModifierGesture(evt):
            evt.Skip()
            return
        key=evt.GetKeyCode()
        if evt.GetKeyCode()==wx.WXK_SPACE: self.announceScores()
        elif key==wx.WXK_DOWN and self.playerTurn and self.dice:
            hasBank=any(action=="bank" for action,data in self.actions)
            selection=self.list.GetSelection()
            if not hasBank and selection==len(self.actions)-1:
                sound("foco de dados.wav")
                ui.message("Último dado: %d"%self.dice[-1])
            else:
                evt.Skip()
        elif key==wx.WXK_UP and self.playerTurn and len(self.dice)==1:
            hasBank=any(action=="bank" for action,data in self.actions)
            selection=self.list.GetSelection()
            if not hasBank and selection==0:
                sound("foco de dados.wav")
                ui.message("Último dado: %d"%self.dice[0])
            else:
                evt.Skip()
        elif key in (wx.WXK_UP,wx.WXK_DOWN) and self.playerTurn:
            hasRoll=any(action=="roll" for action,data in self.actions)
            hasBank=any(action=="bank" for action,data in self.actions)
            hasScoringChoice=any(action=="score" for action,data in self.actions)
            if hasRoll and not hasBank and not hasScoringChoice:
                # Quando lançar é a única ação disponível, anuncie a
                # quantidade correta mesmo que sobrem dados sem pontuação.
                diceCount=self.active
                sound("foco.wav")
                ui.message("Lançar %d dados"%diceCount)
                evt.Skip()
            else:
                evt.Skip()
        elif key in (wx.WXK_UP,wx.WXK_DOWN):
            # Com dados na mesa, deixe a lista navegar pelas combinações sem
            # reposicionar o foco por código.
            evt.Skip()
        elif key in (wx.WXK_LEFT,wx.WXK_RIGHT):
            return
        elif evt.GetKeyCode()==wx.WXK_ESCAPE: return
        else: evt.Skip()

    def onEndGame(self,evt):
        if ask(self,"Tem certeza que deseja encerrar a partida?","Encerrar partida"):
            self.allowClose=True
            self.stopScheduledActions()
            ui.message("Partida encerrada.")
            self.Destroy()

    def schedule(self, delay, callback, *args):
        if not self.gameEnded:
            timer=wx.CallLater(delay,self.runScheduled,callback,args)
            self._timers.append(timer)
            return timer

    def runScheduled(self, callback, args):
        if not self.gameEnded:
            callback(*args)

    def stopScheduledActions(self):
        self.gameEnded=True
        for timer in self._timers:
            try: timer.Stop()
            except Exception: pass
        self._timers=[]

    def onWindowClose(self,evt):
        if self.allowClose: evt.Skip()
        else: evt.Veto()

    def announceScores(self):
        scores=["Sua pontuação: %d pontos."%self.total]
        scores.extend("Pontuação de %s: %d pontos."%(name,self.botScores[name]) for name in self.botNames)
        ui.message(" ".join(scores))

    def refreshActions(self,selection=0):
        scores = ["Você: %d" % self.total] + ["%s: %d" % (name, self.botScores[name]) for name in self.botNames]
        self.points.SetLabel(" | ".join(scores + ["Rodada: %d" % self.turn]))
        if not self.playerTurn:
            name=self.players[self.currentPlayer]
            self.actions=[("info",None)]
            self.list.Set(["Aguardando a jogada de %s."%name])
            self.list.SetSelection(0)
            self.Layout()
            return
        labels=[]; self.actions=[]
        labels.append("Lançar %d dados" % self.active); self.actions.append(("roll",None))
        if self.dice:
            # Apresente primeiro as combinações mais valiosas, mantendo
            # "Lançar N dados" fixo como a primeira ação da lista.
            for label, selectedDice, pts in sorted(self.options(self.dice), key=lambda item: item[2], reverse=True):
                labels.append(label); self.actions.append(("score",(selectedDice,pts,label)))
        if self.turn >= self.settings["bank"] and self.turn >= self.settings["minimum"]:
            labels.append("Guardar pontos: %d" % self.turn); self.actions.append(("bank",None))
        self.list.Set(["%s  %d de %d" % (label,i+1,len(labels)) for i,label in enumerate(labels)])
        self.list.SetSelection(min(selection,len(labels)-1))
        self.Layout()

    def options(self,dice):
        choices=[]; counts={n:dice.count(n) for n in range(1,7)}
        if len(dice)==6 and sorted(dice)==[1,2,3,4,5,6]:
            choices.append(("Escala grande: 200 pontos",dice[:],200))
        elif len(dice)>=5:
            for start in (1,2):
                scale=list(range(start,start+5))
                if all(counts[face] for face in scale):
                    choices.append(("Escala: 100 pontos",scale,100))
        if len(dice)==6 and sorted(counts.values())==[0,0,0,2,2,2]:
            choices.append(("Triple par: 150 pontos",dice[:],150))
        for face in (1,2,3,4,5,6):
            n=counts[face]
            if n>=3:
                base=75 if face==1 else face*10
                for size in range(3,n+1):
                    points=base+100*(size-3)
                    kind={3:"Trio",4:"Pôker",5:"Quina",6:"Sexta"}[size]
                    choices.append(("%s de %d: %d pontos"%(kind,face,points),[face]*size,points))
            if face in (1,5):
                points=10 if face==1 else 5
                choices.extend([("Único %d: %d pontos"%(face,points),[face],points)]*n)
        return choices

    def onActivate(self,evt):
        index=self.list.GetSelection()
        if index<0 or index>=len(self.actions): return
        action,data=self.actions[index]
        if action=="info":
            return
        if action=="roll": self.onRoll()
        elif action=="bank": self.onBank()
        elif action=="score": self.onScore(data)

    def onRoll(self):
        count=self.active; sound("dados.wav"); self.dice=rollDice(count)
        self.diceDisplayValues=self.dice[:]
        self.diceLabel.SetLabel("Dados: %s" % " ".join(map(str,self.diceDisplayValues)))
        self.status.SetLabel(" ")
        if not self.options(self.dice):
            lost=self.turn; self.turn=0; self.active=6; self.dice=[]
            message=random.choice(PLAYER_LOSS_MESSAGES).format(points=lost)
            self.status.SetLabel(message); ui.message(message)
            self.actions=[("info",None)]; self.list.Set(["Jogada perdida. Aguarde a próxima vez."]); self.list.SetSelection(0)
            wx.CallAfter(self.list.SetFocus)
            self.schedule(1400,sound,"perda de pontos.wav"); self.schedule(4000,self.endTurn)
        else:
            self.refreshActions(selection=1); wx.CallAfter(self.list.SetFocus)

    def onScore(self,data):
        selectedDice,pts,label=data
        for face in selectedDice: self.dice.remove(face)
        self.diceLabel.SetLabel("Dados: %s" % (" ".join(map(str,self.dice)) if self.dice else "todos usados"))
        self.turn+=pts; self.active=len(self.dice) or 6; sound("jogada combinada.wav")
        self.status.SetLabel("Você soma %s. Total da jogada: %d pontos."%(label,self.turn))
        ui.message(self.status.GetLabel())
        remainingOptions=self.options(self.dice) if self.dice else []
        self.refreshActions(selection=1 if remainingOptions else 0)
        wx.CallAfter(self.list.SetFocus)

    def onBank(self):
        gained=self.turn; self.total+=gained; self.turn=0; self.active=6; self.dice=[]
        self.diceLabel.SetLabel("Dados: ainda não lançados.")
        self.status.SetLabel("Você contabiliza %d pontos nessa jogada. A sua pontuação total é %d pontos."%(gained,self.total)); ui.message(self.status.GetLabel())
        if self.total>=self.settings["target"]:
            sound("Partida vencida.wav")
            message="Fim de jogo. Você venceu."
            self.allowClose=True; self.stopScheduledActions(); wx.CallAfter(ui.message,message); self.Destroy(); return
        sound("mais pontos.wav")
        self.actions=[("info",None)]; self.list.Set(["Pontos guardados. Aguarde a próxima vez."]); self.list.SetSelection(0)
        wx.CallAfter(self.list.SetFocus)
        self.schedule(1850,self.endTurn)

    def endTurn(self):
        if self.gameEnded: return
        self.dice=[]; self.turn=0; self.active=6
        self.diceLabel.SetLabel("Dados: ainda não lançados.")
        self.currentPlayer=(self.currentPlayer+1)%len(self.players)
        self.playerTurn=(self.currentPlayer==0)
        if self.playerTurn:
            self.list.Enable(True)
            self.turnLabel.SetLabel("É a sua vez."); self.status.SetLabel(" ")
            ui.message(self.turnLabel.GetLabel()); self.refreshActions(); wx.CallAfter(self.list.SetFocus)
        else:
            name=self.players[self.currentPlayer]
            self.aiState={"name":name,"points":0,"dice":[]}
            self.list.Enable(True); self.turnLabel.SetLabel("É a vez de %s." % name)
            self.status.SetLabel("Aguarde o bot jogar."); self.refreshActions()
            ui.message(self.turnLabel.GetLabel()); wx.CallAfter(self.list.SetFocus); wx.CallAfter(self.aiTurn)

    def aiTurn(self):
        if self.gameEnded: return
        self.aiState={"name":self.players[self.currentPlayer],"points":0,"dice":rollDice(6)}
        self.aiRoll()

    def aiRoll(self):
        if self.gameEnded: return
        state=self.aiState; dice=state["dice"]; name=state["name"]
        sound("dados.wav")
        ui.message("%s lança os dados: %s"%(name," ".join(map(str,dice))))
        choices=self.options(dice)
        if not choices:
            message=random.choice(BOT_LOSS_MESSAGES).format(name=name,points=state["points"])
            ui.message(message)
            self.schedule(1400,sound,"perda de pontos.wav"); self.schedule(4000,self.aiFinish)
            return
        state["choice"]=choices[0]
        self.schedule(1400,self.aiSelect)

    def aiSelect(self):
        if self.gameEnded: return
        state=self.aiState; label,selectedDice,pts=state["choice"]
        sound("jogada combinada.wav"); state["points"]+=pts
        for face in selectedDice: state["dice"].remove(face)
        ui.message("%s soma %s"%(state["name"],label))
        if state["points"]>=max(self.settings["bank"],self.settings["minimum"]) or not state["dice"]: self.schedule(700,self.aiBank)
        else:
            state["dice"]=rollDice(len(state["dice"]))
            self.schedule(650,self.aiRoll)

    def aiBank(self):
        if self.gameEnded: return
        state=self.aiState; name=state["name"]; gained=state["points"]
        sound("mais pontos.wav"); self.botScores[name]+=gained; self.refreshActions()
        ui.message("%s contabiliza %d pontos nessa jogada. A pontuação total é de %d pontos."%(name,gained,self.botScores[name]))
        self.schedule(1850,self.aiFinish)

    def aiFinish(self):
        if self.gameEnded: return
        name=self.players[self.currentPlayer]
        if self.botScores[name]>=self.settings["target"]:
            sound("Derrota de jogo.wav")
            message="Fim de jogo. Você perdeu a partida."
            self.allowClose=True; self.stopScheduledActions(); wx.CallAfter(ui.message,message); self.Destroy(); return
        self.endTurn()

    def refresh(self): self.refreshActions()

