import sys
import os
from vosk import Model, KaldiRecognizer
import pyaudio
from PyQt5 import QtWidgets, QtCore, uic
from DiccionarioPersianas import parse_command


class VentanaPrincipal(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("LasPersianas.ui", self)

        self.persianas = {
            "salon": [self.persiana1, self.persiana2, self.persiana3, self.persiana4],
            "salón": [self.persiana1, self.persiana2, self.persiana3, self.persiana4],
            "habitacion": [self.persiana1, self.persiana2, self.persiana3, self.persiana4],
            "habitación": [self.persiana1, self.persiana2, self.persiana3, self.persiana4]
        }

        self.ventanas = [self.ventana1, self.ventana2, self.ventana3]
        self.ocultar_todas_persianas()
        
        self.model = None
        self.recognizer = None
        self.mic = None
        self.stream = None
        self.timer = None
        
        self.show()
        QtCore.QTimer.singleShot(500, self.iniciar_reconocimiento)

    def iniciar_reconocimiento(self):
        try:
            if not os.path.exists("vosk-model-small-es-0.42"):
                return
            self.model = Model("vosk-model-small-es-0.42")
            self.recognizer = KaldiRecognizer(self.model, 16000)
            self.mic = pyaudio.PyAudio()
            self.stream = self.mic.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=8000
            )
            self.stream.start_stream()

            
            self.timer = QtCore.QTimer()
            self.timer.timeout.connect(self.procesar_audio)
            self.timer.start(100)  

        except Exception as e:
            print(f"Error al iniciar reconocimiento: {e}")

    def procesar_audio(self):
        try:
            data = self.stream.read(4000, exception_on_overflow=False)

            if self.recognizer.AcceptWaveform(data):
                result = self.recognizer.Result()
                result = result.replace("{", "")
                result = result.replace("}", "")
                result = result.replace("\n", "")
                result = result.replace("\"", "")
                
               
                if ":" in result:
                    texto = result.split(":")[1].strip()
                    
                    if texto:
                        print(f"Reconocido: {texto}")
                        self.ejecutar_comando(texto)

        except Exception as e:
            print(f"Error procesando audio: {e}")

    def ejecutar_comando(self, frase):
        resultado = parse_command(frase)
        
        accion = resultado.get("accion")
        ubicacion = resultado.get("ubicacion")
        porcentaje = resultado.get("porcentaje")
        
        print(f"Accion: {accion}, Ubicacion: {ubicacion}, Porcentaje: {porcentaje}")
        
        if accion and ubicacion:
            self.procesar_accion(accion, ubicacion, porcentaje)
        elif accion and porcentaje and not ubicacion:
            self.procesar_accion_global(accion, porcentaje)
        else:
            print("No se cumplió ninguna condición")

    def procesar_accion(self, accion, ubicacion, porcentaje):       
        ubicacion_key = ubicacion.lower()
        if ubicacion_key not in self.persianas:
            return

        persianas_ubicacion = self.persianas[ubicacion_key]

        if accion in ["abrir", "abre", "subir", "sube"]:
            if porcentaje is not None:
                self.mostrar_persianas_por_porcentaje(persianas_ubicacion, porcentaje)
            else:
                self.mostrar_persianas(persianas_ubicacion)
        elif accion in ["cerrar", "cierra", "bajar", "baja"]:
            if porcentaje is not None:
                self.mostrar_persianas_por_porcentaje(persianas_ubicacion, porcentaje)
            else:
                self.ocultar_persianas(persianas_ubicacion)

    def procesar_accion_global(self, accion, porcentaje):
        for persianas_ubicacion in self.persianas.values():
            self.mostrar_persianas_por_porcentaje(persianas_ubicacion, porcentaje)

    def mostrar_persianas_por_porcentaje(self, persianas, porcentaje):
        total = len([p for p in persianas if p])
        if total == 0:
            return
            
        if porcentaje == 0:
            cantidad = 0
        elif porcentaje == 25:
            cantidad = 1
        elif porcentaje == 50:
            cantidad = 2
        elif porcentaje == 75:
            cantidad = 3 
        elif porcentaje >= 100:
            cantidad = 4
        else:
            cantidad = round((porcentaje / 100) * total)

        for i, persiana in enumerate(persianas):
            if i < cantidad:
                persiana.show()
            else:
                persiana.hide()

    def mostrar_persianas(self, persianas):
        for p in persianas:
            if p:
                p.show()

    def ocultar_persianas(self, persianas):
        for p in persianas:
            if p:
                p.hide()

    def ocultar_todas_persianas(self):
        for persianas_ubicacion in self.persianas.values():
            self.ocultar_persianas(persianas_ubicacion)

    def closeEvent(self, event):
        if self.timer:
            self.timer.stop()
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        if self.mic:
            self.mic.terminate()
        event.accept()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ventana = VentanaPrincipal()
    sys.exit(app.exec_())