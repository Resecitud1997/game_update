import sys
import os
import requests
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QPushButton, QLabel, QTextEdit, QMessageBox, QGraphicsOpacityEffect, QProgressBar
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve, QTimer
from PyQt6.QtGui import QFont


class FileVerifier(QThread):
    """Hilo para verificar archivos locales sin bloquear la UI"""
    verification_complete = pyqtSignal(bool, str)
    progress_update = pyqtSignal(str)

    def __init__(self, game_path, required_files):
        super().__init__()
        self.game_path = Path(game_path)
        self.required_files = required_files

    def run(self):
        """Verifica que todos los archivos requeridos existan"""
        try:
            if not self.game_path.exists():
                self.verification_complete.emit(False, f"Directorio del juego no encontrado: {self.game_path}")
                return

            missing_files = []
            for file in self.required_files:
                file_path = self.game_path / file
                if not file_path.exists():
                    missing_files.append(file)
                else:
                    self.progress_update.emit(f"✓ Verificado: {file}")

            if missing_files:
                self.verification_complete.emit(
                    False, 
                    f"Faltan {len(missing_files)} archivos:\n" + "\n".join(missing_files)
                )
            else:
                self.verification_complete.emit(True, "Todos los archivos verificados correctamente")

        except Exception as e:
            self.verification_complete.emit(False, f"Error durante verificación: {str(e)}")


class UpdateDownloader(QThread):
    """Hilo para descargar actualizaciones del juego sin bloquear la UI"""
    download_progress = pyqtSignal(int, int)  # downloaded, total
    download_complete = pyqtSignal(bool, str)
    log_message = pyqtSignal(str)

    def __init__(self, update_url, download_path):
        super().__init__()
        self.update_url = https://github.com/Resecitud1997/game_update.zip
        self.download_path = Path(download_path)

    def run(self):
        """Descarga la actualización desde la URL"""
        try:
            self.log_message.emit(f"Conectando a {self.update_url}...")
            
            response = requests.get(self.update_url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            # Asegurar que el directorio existe
            self.download_path.parent.mkdir(parents=True, exist_ok=True)
            
            self.log_message.emit(f"Descargando a {self.download_path}...")
            
            with open(self.download_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        self.download_progress.emit(downloaded, total_size)
            
            self.download_complete.emit(True, f"Actualización descargada correctamente: {self.download_path.name}")
            
        except requests.exceptions.RequestException as e:
            self.download_complete.emit(False, f"Error de conexión: {str(e)}")
        except Exception as e:
            self.download_complete.emit(False, f"Error durante descarga: {str(e)}")


class GameLauncher(QMainWindow):
    """Ventana principal del launcher de juegos"""

    def __init__(self):
        super().__init__()
        self.game_path = Path("/bin")  # Directorio del juego
        self.required_files = ["game.exe"]  # Archivo ejecutable requerido
        self.verifier = None
        self.update_downloader = None
        self.update_url = "https://example.com/game_update.zip"  # URL de actualización (configurable)
        
        self.init_ui()
        self.load_stylesheet()
        self.animate_entry()

    def init_ui(self):
        """Inicializa la interfaz de usuario"""
        self.setWindowTitle("Game Launcher")
        self.setMinimumSize(500, 400)
        
        # Widget central y layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Título
        title_label = QLabel("🎮 Game Launcher")
        title_label.setFont(QFont("Arial", 24, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setObjectName("title_label")
        layout.addWidget(title_label)
        
        # Estado del juego
        self.status_label = QLabel("Estado: No verificado")
        self.status_label.setFont(QFont("Arial", 12))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setObjectName("status_label")
        layout.addWidget(self.status_label)
        
        # Área de logs
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setMaximumHeight(150)
        layout.addWidget(self.log_area)
        
        # Botón de verificar
        self.verify_btn = QPushButton("🔍 Verificar Archivos")
        self.verify_btn.setMinimumHeight(40)
        self.verify_btn.setObjectName("verify_btn")
        self.verify_btn.clicked.connect(self.verify_files)
        layout.addWidget(self.verify_btn)
        
        # Barra de progreso de descarga
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimumHeight(25)
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #1a1f2e;
                border: 2px solid #3a4454;
                border-radius: 8px;
                text-align: center;
                color: #e8d5b7;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4a3a1a, stop:0.5 #6a5a2a, stop:1 #4a3a1a);
                border-radius: 6px;
            }
        """)
        layout.addWidget(self.progress_bar)
        
        # Botón de actualizar
        self.update_btn = QPushButton("🔄 Buscar Actualizaciones")
        self.update_btn.setMinimumHeight(40)
        self.update_btn.setObjectName("verify_btn")
        self.update_btn.clicked.connect(self.check_for_updates)
        layout.addWidget(self.update_btn)
        
        # Botón de jugar
        self.play_btn = QPushButton("▶ JUGAR")
        self.play_btn.setMinimumHeight(50)
        self.play_btn.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        self.play_btn.setEnabled(False)
        self.play_btn.setObjectName("play_btn")
        self.play_btn.clicked.connect(self.launch_game)
        layout.addWidget(self.play_btn)
        
        # Espaciador
        layout.addStretch()
        
        # Guardar referencias para animaciones
        self.widgets_for_animation = [
            title_label,
            self.status_label,
            self.log_area,
            self.verify_btn,
            self.progress_bar,
            self.update_btn,
            self.play_btn
        ]

    def load_stylesheet(self):
        """Carga el stylesheet QSS desde archivo"""
        try:
            style_path = Path(__file__).parent / "styles.qss"
            with open(style_path, 'r', encoding='utf-8') as f:
                self.setStyleSheet(f.read())
        except Exception as e:
            print(f"Error cargando stylesheet: {e}")
    
    def animate_entry(self):
        """Animación de entrada para los widgets"""
        for i, widget in enumerate(self.widgets_for_animation):
            # Configurar opacidad inicial
            widget.setGraphicsEffect(None)
            widget.hide()
            
            # Crear animación de opacidad
            self.fade_in(widget, i * 100)  # 100ms de delay entre cada widget
    
    def fade_in(self, widget, delay_ms=0):
        """Animación de fade-in para un widget"""
        # Crear efecto de opacidad
        opacity_effect = QGraphicsOpacityEffect()
        opacity_effect.setOpacity(0)
        widget.setGraphicsEffect(opacity_effect)
        widget.show()
        
        # Crear animación
        animation = QPropertyAnimation(opacity_effect, b"opacity")
        animation.setDuration(600)
        animation.setStartValue(0)
        animation.setEndValue(1)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        # Iniciar con delay
        if delay_ms > 0:
            QTimer.singleShot(delay_ms, animation.start)
        else:
            animation.start()
    
    def log(self, message):
        """Agrega un mensaje al área de logs"""
        self.log_area.append(message)

    def check_for_updates(self):
        """Verifica y descarga的实际izaciones"""
        self.update_btn.setEnabled(False)
        self.verify_btn.setEnabled(False)
        self.play_btn.setEnabled(False)
        self.log_area.clear()
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.log("Buscando actualizaciones...")
        self.status_label.setText("Estado: Descargando actualización...")
        
        # Ruta donde se guardará la actualización
        update_filename = self.update_url.split('/')[-1]
        download_path = self.game_path / update_filename
        
        self.update_downloader = UpdateDownloader(self.update_url, download_path)
        self.update_downloader.download_progress.connect(self.on_download_progress)
        self.update_downloader.log_message.connect(self.log)
        self.update_downloader.download_complete.connect(self.on_download_complete)
        self.update_downloader.start()

    def on_download_progress(self, downloaded, total):
        """Actualiza la barra de progreso durante la descarga"""
        if total > 0:
            progress = int((downloaded / total) * 100)
            self.progress_bar.setValue(progress)
            self.log(f"Descargando: {downloaded / (1024 * 1024):.1f} MB / {total / (1024 * 1024):.1f} MB")
        else:
            self.progress_bar.setValue(0)

    def on_download_complete(self, success, message):
        """Callback cuando la descarga termina"""
        self.update_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if success:
            self.log(f"✓ {message}")
            self.status_label.setText("Estado: Actualización lista")
            self.status_label.setStyleSheet("color: #ffd700")
            QMessageBox.information(self, "Actualización", "La actualización se ha descargado correctamente. Instálala manualmente.")
        else:
            self.log(f"✗ {message}")
            self.status_label.setText("Estado: Error en descarga")
            self.status_label.setStyleSheet("color: red")
            QMessageBox.critical(self, "Error", f"No se pudo descargar la actualización: {message}")

    def verify_files(self):
        """Inicia la verificación de archivos"""
        self.verify_btn.setEnabled(False)
        self.play_btn.setEnabled(False)
        self.log_area.clear()
        self.log("Iniciando verificación de archivos...")
        self.status_label.setText("Estado: Verificando...")
        
        self.verifier = FileVerifier(self.game_path, self.required_files)
        self.verifier.progress_update.connect(self.log)
        self.verifier.verification_complete.connect(self.on_verification_complete)
        self.verifier.start()

    def on_verification_complete(self, success, message):
        """Callback cuando la verificación termina"""
        self.verify_btn.setEnabled(True)
        
        if success:
            self.log(f"✓ {message}")
            self.status_label.setText("Estado: Listo para jugar")
            self.status_label.setStyleSheet("color: green")
            self.play_btn.setEnabled(True)
        else:
            self.log(f"✗ {message}")
            self.status_label.setText("Estado: Error en verificación")
            self.status_label.setStyleSheet("color: red")
            self.play_btn.setEnabled(False)

    def launch_game(self):
        """Lanza el juego"""
        self.log("Iniciando juego...")
        game_exe = self.game_path / self.required_files[0]
        
        if game_exe.exists():
            try:
                os.startfile(str(game_exe))
                self.log("✓ Juego iniciado correctamente")
                QMessageBox.information(self, "Éxito", "El juego se ha iniciado correctamente")
            except Exception as e:
                self.log(f"✗ Error al iniciar: {str(e)}")
                QMessageBox.critical(self, "Error", f"No se pudo iniciar el juego: {str(e)}")
        else:
            self.log("✗ Ejecutable no encontrado")
            QMessageBox.critical(self, "Error", "El ejecutable del juego no existe")


def main():
    app = QApplication(sys.argv)
    window = GameLauncher()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
