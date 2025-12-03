import sys
from PyQt5 import uic
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QLabel, QPushButton
from PyQt5.QtCore import QTimer, Qt, QPoint
from PyQt5.QtGui import QPixmap, QTransform, QImage
import math


class Juego(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("PistaRecta.ui", self)  # Cargar interfaz hecha en Qt Designer

        self._pixmaps = {}
        
        # Objetos (asegúrate de darles estos objectName en Qt Designer)
        self.jugador = self.findChild(type(self.jugador), "jugador")
        self.meta = self.findChild(type(self.meta), "meta")
        self.inicio = self.findChild(type(self.inicio), "inicio")
        self.pista = self.findChild(type(self.pista), "pista")

        # Fijar tamaño del jugador 
        self.jugador.setFixedSize(60, 60)
 
        # Cargar imágenes
        self.cargar_imagen("label_4", "fondo verde.jpg")
        self.cargar_imagen("label_5", "fondo rojo.jpg")
        self.cargar_imagen("pista", "pista1.png")
        self.cargar_imagen("jugador", "StallionVer.png", keep_aspect=True)

        # Variables de velocidad
        self.velocidad_normal = 5  # Velocidad hacia adelante
        self.velocidad_atras = 2.5  # Mitad de velocidad hacia atrás
        self.velocidad_giro = 2.5   # Velocidad para girar

        # Variables de estado del jugador
        self.angulo = 0  # Ángulo de rotación del jugador (0 = apuntando hacia arriba)
        self.angulo_inicial_giro = 0  # Ángulo cuando empezó el giro
        self.limite_giro = 40  # Límite de grados para girar
        self.direccion_movimiento = 0  # 1 = adelante, -1 = atrás, 0 = parado
        self.en_movimiento = False  # Estado del motor
        self.girando = False  # Estado si está girando
        self.direccion_giro = 0  # 1 = derecha, -1 = izquierda, 0 = no girando
        self.giro_bloqueado = False  # Si el giro está bloqueado por límite
        
        # Estados de las teclas presionadas
        self.teclas_presionadas = {
            Qt.Key_W: False,
            Qt.Key_A: False, 
            Qt.Key_S: False,
            Qt.Key_D: False
        }

        # Timer para movimiento constante
        self.timer = QTimer()
        self.timer.timeout.connect(self.actualizar_movimiento)
        
        # Habilitar el foco de teclado para recibir eventos de teclas
        self.setFocusPolicy(Qt.StrongFocus)

    def esta_en_pista(self, x, y):
        """Verifica si la posición está dentro de los límites de la pista"""
        if not self.pista or not self.pista.pixmap():
            return True  # Si no hay imagen de pista, permitir movimiento
        
        # Obtener el pixmap de la pista
        pixmap_pista = self.pista.pixmap()
        if pixmap_pista.isNull():
            return True
        
        # Convertir a imagen para acceder a píxeles
        imagen_pista = pixmap_pista.toImage()
        
        # Obtener posición del jugador relativa a la pista
        pos_pista = self.pista.pos()
        pos_relativa_x = int(x - pos_pista.x())
        pos_relativa_y = int(y - pos_pista.y())
        
        # Verificar varios puntos del jugador (centro y esquinas)
        jugador_width = self.jugador.width()
        jugador_height = self.jugador.height()
        
        puntos_verificar = [
            (pos_relativa_x + jugador_width // 2, pos_relativa_y + jugador_height // 2),  # Centro
            (pos_relativa_x + 10, pos_relativa_y + 10),  # Esquina superior izquierda
            (pos_relativa_x + jugador_width - 10, pos_relativa_y + 10),  # Esquina superior derecha
            (pos_relativa_x + 10, pos_relativa_y + jugador_height - 10),  # Esquina inferior izquierda
            (pos_relativa_x + jugador_width - 10, pos_relativa_y + jugador_height - 10),  # Esquina inferior derecha
        ]
        
        for px, py in puntos_verificar:
            # Verificar que el punto esté dentro de los límites de la imagen
            if 0 <= px < imagen_pista.width() and 0 <= py < imagen_pista.height():
                # Obtener el color del píxel
                color = imagen_pista.pixelColor(px, py)
                
                # Verificar si el píxel es transparente (fuera de la pista)
                if color.alpha() < 128:
                    return False
                
                # NUEVA LÓGICA: Para pistas oscuras de asfalto
                # Detectar el CÉSPED verde o áreas fuera de pista
                # El asfalto es gris oscuro, el césped es verde
                
                # Detectar verde (césped)
                if color.green() > color.red() + 20 and color.green() > color.blue() + 20:
                    return False
                
                # Detectar colores muy brillantes que no sean líneas blancas/amarillas
                # (como el fondo si es de otro color)
                brillo = (color.red() + color.green() + color.blue()) / 3
                
                # Si es muy brillante Y no es blanco/amarillo (líneas de pista)
                if brillo > 200:
                    # Verificar si es blanco (líneas de la pista - permitido)
                    if abs(color.red() - color.green()) < 30 and abs(color.red() - color.blue()) < 30:
                        continue  # Es línea blanca, está bien
                    # Verificar si es amarillo (líneas de la pista - permitido)
                    if color.red() > 200 and color.green() > 180 and color.blue() < 100:
                        continue  # Es línea amarilla, está bien
                    # Si es muy brillante pero no es línea, está fuera
                    return False
                    
            else:
                return False  # Fuera de los límites de la imagen de pista
        
        return True

    def keyPressEvent(self, event):
        """Maneja las teclas presionadas"""
        key = event.key()
        
        if key in self.teclas_presionadas:
            # Solo procesar si la tecla no estaba ya presionada (evitar repetición)
            if not self.teclas_presionadas[key]:
                self.teclas_presionadas[key] = True
                
                if key == Qt.Key_W:
                    # Avanzar hacia adelante
                    self.direccion_movimiento = 1
                    self.en_movimiento = True
                    self.girando = False
                    if not self.timer.isActive():
                        self.timer.start(30)
                        
                elif key == Qt.Key_S:
                    # Retroceder
                    self.direccion_movimiento = -1
                    self.en_movimiento = True
                    self.girando = False
                    if not self.timer.isActive():
                        self.timer.start(30)
                        
                elif key == Qt.Key_A:
                    # Girar izquierda - detener movimiento
                    if not self.giro_bloqueado:
                        self.direccion_movimiento = 0
                        self.en_movimiento = False
                        self.iniciar_giro(-1)  # Izquierda
                        
                elif key == Qt.Key_D:
                    # Girar derecha - detener movimiento
                    if not self.giro_bloqueado:
                        self.direccion_movimiento = 0
                        self.en_movimiento = False
                        self.iniciar_giro(1)  # Derecha
        
        elif key == Qt.Key_Space:
            self.stop()  # Detener todo
            
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        """Maneja las teclas soltadas"""
        key = event.key()
        
        if key in self.teclas_presionadas:
            self.teclas_presionadas[key] = False
            
            # Si suelta A o D, desbloquear el giro para permitir nuevo giro
            if key == Qt.Key_A or key == Qt.Key_D:
                self.detener_giro()
                self.giro_bloqueado = False  # Desbloquear para permitir nuevo giro
            
        super().keyReleaseEvent(event)

    def actualizar_movimiento(self):
    

    # Si el auto está en movimiento
        if self.en_movimiento and self.direccion_movimiento != 0:
            # Control de dirección con A/D mientras se mueve
            if self.teclas_presionadas[Qt.Key_A]:
                self.angulo -= self.velocidad_giro * 0.8  # giro suave
            elif self.teclas_presionadas[Qt.Key_D]:
                self.angulo += self.velocidad_giro * 0.8

            # Mantener el ángulo en rango 0-360
            self.angulo = self.angulo % 360
            self.rotar_jugador()

            # Convertir ángulo a radianes
            angulo_rad = math.radians(self.angulo)
            
            # Movimiento hacia adelante o atrás
            if self.direccion_movimiento == 1:  # Adelante
                dx = math.sin(angulo_rad) * self.velocidad_normal
                dy = -math.cos(angulo_rad) * self.velocidad_normal
            else:  # Atrás
                dx = -math.sin(angulo_rad) * self.velocidad_atras
                dy = math.cos(angulo_rad) * self.velocidad_atras

            self.mover_jugador(dx, dy)

        else:
            # Si no hay movimiento, detener el timer
            self.timer.stop()


    def iniciar_giro(self, direccion):
        """Inicia un giro limitado a 40 grados"""
        self.angulo_inicial_giro = self.angulo
        self.direccion_giro = direccion  # -1 para izquierda, 1 para derecha
        self.girando = True
        if not self.timer.isActive():
            self.timer.start(30)
    
    def detener_giro(self):
        """Detiene el giro actual"""
        self.girando = False
        self.direccion_giro = 0
        # Si no hay movimiento activo, detener el timer
        if not self.en_movimiento:
            self.timer.stop()

    def mover_jugador(self, dx, dy):
        """Mueve el jugador en la dirección especificada"""
        x_nueva = self.jugador.x() + dx
        y_nueva = self.jugador.y() + dy

        # Verificar límites de la ventana
        if x_nueva < 0 or x_nueva > self.width() - self.jugador.width():
            return
        if y_nueva < 0 or y_nueva > self.height() - self.jugador.height():
            return
        
        # Verificar si la nueva posición está dentro de la pista
        if not self.esta_en_pista(x_nueva, y_nueva):
            return  # No permitir el movimiento
        
        # Si pasa todas las validaciones, mover el jugador
        self.jugador.move(int(x_nueva), int(y_nueva))

        # Revisar si llegó a la meta
        if self.jugador.geometry().intersects(self.meta.geometry()):
            QMessageBox.information(self, "¡Ganaste!", "Has llegado a la meta")
            self.jugador.move(self.inicio.x(), self.inicio.y())
            self.angulo = 0  # Resetear ángulo
            self.stop()

    def rotar_jugador(self):
        """Aplica la rotación visual al jugador"""
        if "jugador" in self._pixmaps:
            pixmap_original = self._pixmaps["jugador"]
            
            # Crear transformación de rotación
            transform = QTransform()
            transform.rotate(self.angulo)
            
            # Aplicar rotación
            pixmap_rotado = pixmap_original.transformed(transform, Qt.SmoothTransformation)
            
            # Escalar y aplicar
            self._scale_and_set(self.jugador, pixmap_rotado, keep_aspect=True)

    def _scale_and_set(self, label, pixmap, keep_aspect=False):
        """Escalar y aplicar pixmap al label"""
        if not label or pixmap.isNull():
            return
        
        w, h = label.width(), label.height()
        if w > 0 and h > 0:
            scaled = pixmap.scaled(
                label.size(),
                Qt.KeepAspectRatio if keep_aspect else Qt.IgnoreAspectRatio,
                Qt.SmoothTransformation
            )
            label.setPixmap(scaled)
            label.setScaledContents(False if keep_aspect else True)
        else:
            label.setPixmap(pixmap)
            label.setScaledContents(False)

    def cargar_imagen(self, label_name, imagen_path, keep_aspect=False):
        """Cargar imagen en cualquier label (jugador o fondo)"""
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

    def set_direction(self, dx, dy):
        """Define la dirección y enciende el movimiento constante (funcionalidad original de botones)"""
        self.dx, self.dy = dx, dy
        if not self.timer.isActive():
            self.timer.start(30)

    def mover(self):
        """Movimiento constante del jugador (funcionalidad original de botones)"""
        x = self.jugador.x() + self.dx
        y = self.jugador.y() + self.dy

        # Mantener dentro de la ventana
        if 0 <= x <= self.width() - self.jugador.width() and 0 <= y <= self.height() - self.jugador.height():
            self.jugador.move(x, y)

        # Revisar si llegó a la meta
        if self.jugador.geometry().intersects(self.meta.geometry()):
            QMessageBox.information(self, "¡Ganaste!", "Has llegado a la meta 🎉")
            self.jugador.move(self.inicio.x(), self.inicio.y())
            self.stop()

    def stop(self):
        """Detiene todo el movimiento y apaga el motor"""
        self.timer.stop()
        self.direccion_movimiento = 0
        self.en_movimiento = False
        self.detener_giro()
        self.giro_bloqueado = False  # Desbloquear giro al frenar
        # Resetear estados de teclas
        for key in self.teclas_presionadas:
            self.teclas_presionadas[key] = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Reescalar todos los pixmaps cuando la ventana cambie de tamaño
        for name, pix in self._pixmaps.items():
            label = self.findChild(QLabel, name)
            if label and name != "jugador":  # No reescalar jugador aquí, se hace en rotar_jugador
                self._scale_and_set(label, pix, keep_aspect=(name == "jugador"))
        
        # Aplicar rotación actual al jugador
        if hasattr(self, 'angulo'):
            self.rotar_jugador()

    def showEvent(self, event):
        super().showEvent(event)
        # Asegurar que al mostrarse la ventana se escalen correctamente
        for name, pix in self._pixmaps.items():
            label = self.findChild(QLabel, name)
            if label and name != "jugador":
                self._scale_and_set(label, pix, keep_aspect=(name == "jugador"))
        
        # Aplicar rotación inicial al jugador
        if hasattr(self, 'angulo'):
            self.rotar_jugador()
            
        self.jugador.raise_()
    

if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = Juego()
    ventana.show()
    sys.exit(app.exec_())