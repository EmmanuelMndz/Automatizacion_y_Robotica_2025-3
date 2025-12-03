import sys
from PyQt5 import uic
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QLabel, QWidget
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QPixmap, QTransform, QPainter, QPen, QColor
import math


class SensorOverlay(QWidget):
    """Widget transparente para dibujar los sensores encima de todo."""
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_juego = parent
        # Hacer el widget completamente transparente
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        
    def paintEvent(self, event):
        """Dibuja los sensores."""
        if not self.parent_juego.mostrar_sensores:
            return
            
        if not hasattr(self.parent_juego, 'lecturas_sensores') or not self.parent_juego.lecturas_sensores:
            return
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Posición central del auto
        centro_x = self.parent_juego.jugador.x() + self.parent_juego.jugador.width() // 2
        centro_y = self.parent_juego.jugador.y() + self.parent_juego.jugador.height() // 2
        
        # Definir sensores con diferentes distancias
        sensores_config = [
            ('izquierda', self.parent_juego.angulo - 30, self.parent_juego.distancia_sensor),
            ('centro_izq', self.parent_juego.angulo - 15, self.parent_juego.distancia_sensor),
            ('centro', self.parent_juego.angulo, self.parent_juego.distancia_sensor * 1.3),  # 50% más largo
            ('centro_der', self.parent_juego.angulo + 15, self.parent_juego.distancia_sensor),
            ('derecha', self.parent_juego.angulo + 30, self.parent_juego.distancia_sensor)
        ]
        
        for nombre, angulo, distancia in sensores_config:
            # Calcular posición del sensor
            angulo_rad = math.radians(angulo)
            sensor_x = centro_x + math.sin(angulo_rad) * distancia
            sensor_y = centro_y - math.cos(angulo_rad) * distancia
            
            # Color según lectura
            if nombre in self.parent_juego.lecturas_sensores:
                detecta_pista = self.parent_juego.lecturas_sensores[nombre]
                if detecta_pista:
                    color = QColor(0, 255, 0, 220)  # Verde brillante
                else:
                    color = QColor(255, 0, 0, 220)  # Rojo brillante
            else:
                color = QColor(128, 128, 128, 220)  # Gris
            
            # Dibujar línea del sensor
            pen = QPen(color, 4)
            painter.setPen(pen)
            painter.drawLine(int(centro_x), int(centro_y), int(sensor_x), int(sensor_y))
            
            # Dibujar punto al final del sensor
            painter.setBrush(color)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(int(sensor_x - 6), int(sensor_y - 6), 12, 12)
        
        painter.end()


class Juego(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("PistaPractica.ui", self)

        self._pixmaps = {}

        # Objetos UI
        self.jugador = self.findChild(QLabel, "jugador")
        self.meta = self.findChild(QLabel, "meta")
        self.inicio = self.findChild(QLabel, "inicio")
        self.pista = self.findChild(QLabel, "pista")

        # Ajuste del tamaño del auto
        self.jugador.setFixedSize(60, 60)
        
        # Hacer que el jugador no bloquee los eventos de pintura
        self.jugador.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        
        # Cargar imágenes
        self.cargar_imagen("pista", "Pista6.jpeg")
        self.cargar_imagen("jugador", "StallionVer.png", keep_aspect=True)

        # Parámetros de movimiento
        self.velocidad_normal = 3
        self.velocidad_atras = 1.5
        self.velocidad_giro = 2.5
        
        # Estado del auto
        self.angulo = 0
        self.movimiento_activo = 0  # 1 = adelante, -1 = atrás, 0 = detenido
        
        # Estado de las teclas de giro
        self.tecla_a = False
        self.tecla_d = False

        # SENSORES
        self.mostrar_sensores = False  # Cambiar a True para visualizar
        self.distancia_sensor = 40  # Distancia de proyección en pixeles
        self.num_puntos_escaneo = 5  # Puntos a verificar por sensor (reducido para menos falsos positivos)
        self.lecturas_sensores = {}  # Almacena las últimas lecturas
        
        # MODO AUTOMÁTICO
        self.modo_automatico = True  # Activar conducción automática
        self.retrocediendo = False  # Flag para saber si está en reversa
        self.tiempo_retroceso = 0  # Contador para tiempo de retroceso
        self.tiempo_retroceso_max = 70  # 2 segundos a 30 FPS (60 frames)
        self.tiempo_giro_inicio = 30  # Empieza a girar después de 1 segundo (30 frames)
        self.pausado_despues_retroceso = False  # Flag para pausa después de retroceder
        self.tiempo_pausa = 0  # Contador para la pausa
        self.tiempo_pausa_max = 15  # 0.5 segundos de pausa
        self.ignorar_centro = False  # Flag para ignorar obstáculos del centro
        self.frames_ignorando_centro = 0  # Contador de frames ignorando centro
        self.frames_ignorar_centro_max = 150  # 5 segundos a 30 FPS (150 frames)
        
        # Crear overlay para dibujar sensores encima de todo
        self.overlay_sensores = SensorOverlay(self)
        self.overlay_sensores.setGeometry(self.geometry())
        self.overlay_sensores.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.overlay_sensores.show()
        self.overlay_sensores.raise_()

        # Timer de movimiento continuo
        self.timer = QTimer()
        self.timer.timeout.connect(self.actualizar_juego)
        self.timer.start(30)
        self.setFocusPolicy(Qt.StrongFocus)
        
        # Iniciar en modo automático avanzando
        if self.modo_automatico:
            self.movimiento_activo = 1
            print("🤖 Modo automático iniciado - El auto comenzará a moverse")

    # DETECCIÓN DE PISTA

    def esta_en_pista(self, x, y):
        """
        Verifica si el jugador está sobre la pista gris.
        Cualquier color que NO sea gris se considera obstáculo.
        """
        if not self.pista or not self.pista.pixmap():
            return True

        imagen = self.pista.pixmap().toImage()
        pos_pista = self.pista.pos()

        # Centro del jugador
        px = int(x - pos_pista.x() + self.jugador.width() // 2)
        py = int(y - pos_pista.y() + self.jugador.height() // 2)

        # Si está fuera de los límites de la imagen, es obstáculo
        if not (0 <= px < imagen.width() and 0 <= py < imagen.height()):
            return False
        
        color = imagen.pixelColor(px, py)
        r, g, b = color.red(), color.green(), color.blue()
        
        # SOLO acepta GRIS como pista válida
        # Es gris si:
        # 1. Los componentes RGB son muy similares entre sí (diferencia < 20)
        # 2. No es muy oscuro (promedio > 60) - evita negro
        # 3. No es muy claro (promedio < 240) - evita blanco puro
        
        promedio = (r + g + b) / 3
        max_diff = max(abs(r - g), abs(r - b), abs(g - b))
        
        # Solo considera válido si es gris dentro del rango
        if max_diff < 20 and 60 < promedio < 240:
            return True
        
        # Cualquier otro color (negro, blanco, colores) = OBSTÁCULO
        return False

    # SISTEMA DE SENSORES

    def control_automatico(self):
        """
        Lógica de conducción automática basada en sensores.
        - Si detecta obstáculo a los lados: gira al lado contrario
        - Si solo el centro detecta obstáculo: retrocede 1 seg girando, para 0.5 seg, avanza recto
        - Siempre intenta avanzar
        """
        if not self.modo_automatico:
            return
        
        sensores = self.lecturas_sensores
        
        # Si no hay lecturas aún, no hacer nada
        if not sensores:
            return
        
        # Manejar pausa después de retroceso
        if self.pausado_despues_retroceso:
            self.tiempo_pausa += 1
            self.movimiento_activo = 0  # Detenido
            self.tecla_a = False
            self.tecla_d = False
            
            if self.tiempo_pausa >= self.tiempo_pausa_max:
                # Terminar pausa y volver a avanzar recto
                self.pausado_despues_retroceso = False
                self.tiempo_pausa = 0
                self.movimiento_activo = 1  # Volver a avanzar
                # Activar modo ignorar centro por los siguientes 150 frames
                self.ignorar_centro = True
                self.frames_ignorando_centro = 0
                print("➡️ Continuando recto (ignorando obstáculos centro por 150 frames)")
            return
        
        # Manejar retroceso
        if self.retrocediendo:
            self.tiempo_retroceso += 1
            self.movimiento_activo = -1  # Reversa
            
            # Girar a la derecha solo después del primer segundo (frame 30+)
            if self.tiempo_retroceso > self.tiempo_giro_inicio:
                self.tecla_d = True  # Girar a la derecha
                self.tecla_a = False
            else:
                # Primer segundo: retroceder recto sin girar
                self.tecla_d = False
                self.tecla_a = False
            
            if self.tiempo_retroceso >= self.tiempo_retroceso_max:
                # Terminar retroceso e iniciar pausa
                print("⏸️ Deteniendo antes de avanzar")
                self.retrocediendo = False
                self.tiempo_retroceso = 0
                self.pausado_despues_retroceso = True
                self.tiempo_pausa = 0
                self.tecla_d = False  # Dejar de girar
            return  # No hacer más decisiones mientras retrocede
        
        # Verificar sensores
        izq = sensores.get('izquierda', True)
        centro_izq = sensores.get('centro_izq', True)
        centro = sensores.get('centro', True)
        centro_der = sensores.get('centro_der', True)
        der = sensores.get('derecha', True)
        
        # Manejar contador de frames ignorando centro
        if self.ignorar_centro:
            self.frames_ignorando_centro += 1
            if self.frames_ignorando_centro >= self.frames_ignorar_centro_max:
                # Terminar periodo de ignorar centro
                self.ignorar_centro = False
                self.frames_ignorando_centro = 0
                print("✅ Fin del periodo de ignorar obstáculos centro")
        
        # CASO 1: Solo el centro detecta obstáculo - RETROCEDER Y GIRAR DERECHA
        # (IGNORAR si está en periodo de ignorar centro)
        if not centro and izq and centro_izq and centro_der and der:
            if self.ignorar_centro:
                # Ignorar obstáculo del centro y seguir avanzando
                print(f"⚠️ Obstáculo centro detectado pero IGNORADO (frame {self.frames_ignorando_centro}/150)")
                self.movimiento_activo = 1  # Seguir avanzando
                self.tecla_a = False
                self.tecla_d = False
            else:
                # Retroceder normalmente
                print("⚠️ Obstáculo al frente - RETROCEDIENDO Y GIRANDO DERECHA")
                self.movimiento_activo = -1  # Activar reversa
                self.retrocediendo = True
                self.tiempo_retroceso = 0
                self.tecla_a = False
                self.tecla_d = True  # Girar a la derecha mientras retrocede
            return
        
        # CASO 2: Obstáculo a la IZQUIERDA - girar DERECHA
        if (not izq or not centro_izq) and der:
            print("🔴 Obstáculo izquierda - Girando DERECHA")
            self.movimiento_activo = 1  # Seguir avanzando
            self.tecla_a = False
            self.tecla_d = True  # Girar derecha
            return
        
        # CASO 3: Obstáculo a la DERECHA - girar IZQUIERDA
        if (not der or not centro_der) and izq:
            print("🔴 Obstáculo derecha - Girando IZQUIERDA")
            self.movimiento_activo = 1  # Seguir avanzando
            self.tecla_a = True  # Girar izquierda
            self.tecla_d = False
            return
        
        # CASO 4: Todos los sensores detectan obstáculo - RETROCEDER Y GIRAR
        # (También respetar el periodo de ignorar centro)
        if not centro and not izq and not der:
            if self.ignorar_centro:
                # Ignorar el obstáculo del centro, seguir avanzando
                print(f"🚨 Múltiples obstáculos pero centro IGNORADO (frame {self.frames_ignorando_centro}/150)")
                self.movimiento_activo = 1  # Seguir avanzando
                self.tecla_a = False
                self.tecla_d = False
            else:
                # Retroceder normalmente
                print("🚨 Obstáculos por todos lados - RETROCEDIENDO Y GIRANDO DERECHA")
                self.movimiento_activo = -1  # Activar reversa
                self.retrocediendo = True
                self.tiempo_retroceso = 0
                self.tecla_a = False
                self.tecla_d = True  # Girar a la derecha mientras retrocede
            return
        
        # CASO 5: Camino despejado - seguir recto
        if centro and centro_izq and centro_der:
            self.movimiento_activo = 1  # Avanzar
            self.tecla_a = False
            self.tecla_d = False

    def obtener_lecturas_sensores(self):
        """
        Proyecta sensores desde el auto y verifica si detectan pista válida.
        Escanea múltiples puntos a lo largo del sensor para mejor detección.
        Retorna un diccionario con las lecturas de cada sensor.
        True = detecta pista gris (seguro)
        False = detecta negro o fuera de límites (peligro)
        """
        # Posición central del auto
        centro_x = self.jugador.x() + self.jugador.width() // 2
        centro_y = self.jugador.y() + self.jugador.height() // 2
        
        # Ángulos de los sensores relativos al auto con sus distancias
        # Reducidos de 45° a 30° en los laterales para mejor detección en curvas
        angulos_sensores = {
            'izquierda': (self.angulo - 37, self.distancia_sensor),      # 30° a la izquierda (antes 45°)
            'centro_izq': (self.angulo - 15, self.distancia_sensor),     # 15° a la izquierda (antes 20°)
            'centro': (self.angulo, self.distancia_sensor * 1.25),        # Recto adelante (más largo)
            'centro_der': (self.angulo + 15, self.distancia_sensor),     # 15° a la derecha (antes 20°)
            'derecha': (self.angulo + 37, self.distancia_sensor)         # 30° a la derecha (antes 45°)
        }
        
        lecturas = {}
        
        for nombre, (angulo, distancia) in angulos_sensores.items():
            angulo_rad = math.radians(angulo)
            
            # Escanear múltiples puntos a lo largo del sensor
            sensor_detecta_pista = True
            
            for i in range(1, self.num_puntos_escaneo + 1):
                # Calcular posición de cada punto intermedio
                distancia_actual = (distancia / self.num_puntos_escaneo) * i
                sensor_x = centro_x + math.sin(angulo_rad) * distancia_actual
                sensor_y = centro_y - math.cos(angulo_rad) * distancia_actual
                
                # Si algún punto detecta peligro, el sensor marca peligro
                if not self.esta_en_pista(sensor_x, sensor_y):
                    sensor_detecta_pista = False
                    break  # No necesitamos seguir verificando
            
            lecturas[nombre] = sensor_detecta_pista
        
        return lecturas

    # ENTRADAS DE TECLADO

    def keyPressEvent(self, event):
        if event.isAutoRepeat():  # Ignorar repeticiones automáticas
            return
            
        key = event.key()

        # Modo manual
        if not self.modo_automatico:
            if key == Qt.Key_W:
                # Alternar movimiento adelante
                if self.movimiento_activo == 1:
                    self.movimiento_activo = 0  # Detener si ya estaba avanzando
                else:
                    self.movimiento_activo = 1  # Iniciar avance
                    
            elif key == Qt.Key_S:
                # Alternar movimiento atrás
                if self.movimiento_activo == -1:
                    self.movimiento_activo = 0  # Detener si ya estaba retrocediendo
                else:
                    self.movimiento_activo = -1  # Iniciar retroceso
                    
            elif key == Qt.Key_A:
                self.tecla_a = True
            elif key == Qt.Key_D:
                self.tecla_d = True
            elif key == Qt.Key_Space:
                # Detener completamente con espacio
                self.movimiento_activo = 0
        
        # Teclas disponibles en cualquier modo
        if key == Qt.Key_V:  # V de "Ver sensores"
            # Alternar visualización de sensores
            self.mostrar_sensores = not self.mostrar_sensores
            print(f"Visualización de sensores: {'ACTIVADA' if self.mostrar_sensores else 'DESACTIVADA'}")
            self.overlay_sensores.update()  # Forzar redibujado del overlay
        
        elif key == Qt.Key_M:  # M de "Modo"
            # Alternar modo automático/manual
            self.modo_automatico = not self.modo_automatico
            if self.modo_automatico:
                print("🤖 MODO AUTOMÁTICO ACTIVADO")
                self.movimiento_activo = 1  # Comenzar a avanzar
            else:
                print("🎮 MODO MANUAL ACTIVADO")
                self.movimiento_activo = 0  # Detener
                self.tecla_a = False
                self.tecla_d = False

        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.isAutoRepeat():
            return
            
        key = event.key()

        # Solo procesar en modo manual
        if not self.modo_automatico:
            if key == Qt.Key_A:
                self.tecla_a = False
            elif key == Qt.Key_D:
                self.tecla_d = False

        super().keyReleaseEvent(event)

    # MOVIMIENTO DEL AUTO
   
    def actualizar_juego(self):
        """Actualiza el estado del juego cada frame."""
        
        # Actualizar lecturas de sensores cada frame
        self.lecturas_sensores = self.obtener_lecturas_sensores()
        
        # Ejecutar control automático
        if self.modo_automatico:
            self.control_automatico()
        
        # DEBUG: Imprimir lecturas de sensores (comentar si molesta)
        if self.movimiento_activo != 0 and not self.modo_automatico:
            print(f"Sensores - I:{self.lecturas_sensores['izquierda']}, "
                  f"CI:{self.lecturas_sensores['centro_izq']}, "
                  f"C:{self.lecturas_sensores['centro']}, "
                  f"CD:{self.lecturas_sensores['centro_der']}, "
                  f"D:{self.lecturas_sensores['derecha']}")
        
        # Girar si hay movimiento activo (solo en modo manual)
        if self.movimiento_activo != 0 and not self.modo_automatico:
            if self.tecla_a:
                self.angulo -= self.velocidad_giro
                self.rotar_jugador()
            elif self.tecla_d:
                self.angulo += self.velocidad_giro
                self.rotar_jugador()
        
        # Girar en modo automático
        if self.movimiento_activo != 0 and self.modo_automatico:
            if self.tecla_a:
                self.angulo -= self.velocidad_giro
                self.rotar_jugador()
            elif self.tecla_d:
                self.angulo += self.velocidad_giro
                self.rotar_jugador()

        # Movimiento continuo según estado
        if self.movimiento_activo == 1:  # Adelante
            angulo_rad = math.radians(self.angulo)
            dx = math.sin(angulo_rad) * self.velocidad_normal
            dy = -math.cos(angulo_rad) * self.velocidad_normal
            self.mover_jugador(dx, dy)
        elif self.movimiento_activo == -1:  # Atrás
            angulo_rad = math.radians(self.angulo)
            dx = -math.sin(angulo_rad) * self.velocidad_atras
            dy = math.cos(angulo_rad) * self.velocidad_atras
            self.mover_jugador(dx, dy)
        
        # Redibujar overlay de sensores
        if self.mostrar_sensores:
            self.overlay_sensores.update()

    def mover_jugador(self, dx, dy):
        x_nueva = self.jugador.x() + dx
        y_nueva = self.jugador.y() + dy

        # Detección de pista
        if not self.esta_en_pista(x_nueva, y_nueva):
            QMessageBox.warning(self, "Fuera de pista", "¡Chocaste!")
            self.jugador.move(self.inicio.x(), self.inicio.y())
            self.angulo = 0
            self.movimiento_activo = 0
            self.rotar_jugador()
            return

        # Movimiento válido
        self.jugador.move(int(x_nueva), int(y_nueva))

        # Meta
        if self.meta and self.jugador.geometry().intersects(self.meta.geometry()):
            QMessageBox.information(self, "¡Ganaste!", "Has llegado a la meta 🎉")
            self.jugador.move(self.inicio.x(), self.inicio.y())
            self.angulo = 0
            self.movimiento_activo = 0
            self.rotar_jugador()

    # UTILIDADES

    def rotar_jugador(self):
        if "jugador" in self._pixmaps:
            pixmap_original = self._pixmaps["jugador"]
            transform = QTransform()
            transform.rotate(self.angulo)
            pixmap_rotado = pixmap_original.transformed(transform, Qt.SmoothTransformation)
            self._scale_and_set(self.jugador, pixmap_rotado, keep_aspect=True)

    def _scale_and_set(self, label, pixmap, keep_aspect=False):
        if not label or pixmap.isNull():
            return
        scaled = pixmap.scaled(
            label.size(),
            Qt.KeepAspectRatio if keep_aspect else Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation
        )
        label.setPixmap(scaled)
        label.setScaledContents(False if keep_aspect else True)

    def cargar_imagen(self, label_name, imagen_path, keep_aspect=False):
        label = self.findChild(QLabel, label_name)
        if not label:
            print(f"[cargar_imagen] QLabel '{label_name}' no encontrado")
            return
        pixmap = QPixmap(imagen_path)
        if pixmap.isNull():
            print(f"[cargar_imagen] No se pudo abrir imagen: {imagen_path}")
            return
        self._pixmaps[label_name] = pixmap
        self._scale_and_set(label, pixmap, keep_aspect)

    def stop(self):
        """Detiene completamente el movimiento."""
        self.movimiento_activo = 0
        self.tecla_a = False
        self.tecla_d = False

    def showEvent(self, event):
        super().showEvent(event)
        for name, pix in self._pixmaps.items():
            label = self.findChild(QLabel, name)
            if label and name != "jugador":
                self._scale_and_set(label, pix, keep_aspect=(name == "jugador"))
        if hasattr(self, 'angulo'):
            self.rotar_jugador()
        self.jugador.raise_()
        # Asegurar que el overlay esté encima de todo
        if hasattr(self, 'overlay_sensores'):
            self.overlay_sensores.raise_()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = Juego()
    ventana.show()
    sys.exit(app.exec_())