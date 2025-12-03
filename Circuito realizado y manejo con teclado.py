import sys
from PyQt5 import uic
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QLabel
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QPixmap, QTransform
import math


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

        # Timer de movimiento continuo
        self.timer = QTimer()
        self.timer.timeout.connect(self.actualizar_juego)
        self.timer.start(30)
        self.setFocusPolicy(Qt.StrongFocus)

    # DETECCIÓN DE PISTA

    def esta_en_pista(self, x, y):
        """Verifica si el jugador está sobre la pista gris (si toca negro => fuera)."""
        if not self.pista or not self.pista.pixmap():
            return True

        imagen = self.pista.pixmap().toImage()
        pos_pista = self.pista.pos()

        # Centro del jugador
        px = int(x - pos_pista.x() + self.jugador.width() // 2)
        py = int(y - pos_pista.y() + self.jugador.height() // 2)

        if 0 <= px < imagen.width() and 0 <= py < imagen.height():
            color = imagen.pixelColor(px, py)
            # Detectar gris (zona válida)
            if abs(color.red() - color.green()) < 15 and abs(color.red() - color.blue()) < 15 and color.red() > 50:
                return True
        return False

    # ENTRADAS DE TECLADO

    def keyPressEvent(self, event):
        if event.isAutoRepeat():  # Ignorar repeticiones automáticas
            return
            
        key = event.key()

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

        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.isAutoRepeat():
            return
            
        key = event.key()

        if key == Qt.Key_A:
            self.tecla_a = False
        elif key == Qt.Key_D:
            self.tecla_d = False

        super().keyReleaseEvent(event)

    # MOVIMIENTO DEL AUTO
   
    def actualizar_juego(self):
        """Actualiza el estado del juego cada frame."""
        # Girar si hay movimiento activo
        if self.movimiento_activo != 0:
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


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = Juego()
    ventana.show()
    sys.exit(app.exec_())
    