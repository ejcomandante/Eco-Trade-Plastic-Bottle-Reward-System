from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy

from screens.common import button, card, page


class RewardScreen(QWidget):
    """Sector 5 reward reveal screen with Sector 7 MP4 playback."""

    VIDEO_FILES = {
        "Pencil": "pencil.mp4",
        "Black Ballpen": "ballpen.mp4",
        "Eraser": "eraser.mp4",
        "Sharpener": "sharpener.mp4",
        "Correction Tape": "correction tape.mp4",
        # Sector 7 supplied no Glue animation. Do not substitute an unrelated clip.
    }
    SHUFFLE_FRAMES = (
        "Pencil", "Glue", "Sharpener", "Black Ballpen",
        "Correction Tape", "Eraser",
    )

    def __init__(self, nav, controller):
        super().__init__()
        self.nav = nav
        self.controller = controller
        self._shuffle_index = 0
        self._active = False
        self._video_dir = Path(__file__).resolve().parents[1] / "assets" / "sector7_reward_videos"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(14)
        heading = QLabel("Your reward is being selected!")
        heading.setObjectName("title")
        layout.addWidget(heading)
        subtitle = QLabel("The machine selects the reward. The student does not choose it.")
        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        panel, panel_layout = card("Sector 7 reward animation")
        self.status = QLabel("Preparing reward selection…")
        self.status.setObjectName("bigNumber")
        self.status.setWordWrap(True)
        panel_layout.addWidget(self.status)

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumHeight(240)
        self.video_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.video_widget.hide()
        panel_layout.addWidget(self.video_widget, 1)
        layout.addWidget(panel, 1)

        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video_widget)
        self.player.errorOccurred.connect(self._video_error)
        self.player.mediaStatusChanged.connect(self._media_status_changed)

        self.shuffle_timer = QTimer(self)
        self.shuffle_timer.setInterval(140)
        self.shuffle_timer.timeout.connect(self._shuffle_step)

        self.continue_button = button("Continue", lambda: self.nav.go("dispensing"))
        self.continue_button.setEnabled(False)
        layout.addWidget(self.continue_button)
        layout.addWidget(button("Back", self._go_back, secondary=True))

    def showEvent(self, event):
        super().showEvent(event)
        self._active = True
        self.player.stop()
        self.video_widget.hide()
        self.continue_button.setEnabled(False)
        selected = self.controller.selected_reward
        if not selected:
            self.status.setText("Sector 7 Code Required — reward selection is not available.")
            return
        self._selected = selected
        self._shuffle_index = 0
        self.status.setText("Shuffling…")
        self.shuffle_timer.start()

    def hideEvent(self, event):
        self._active = False
        self.shuffle_timer.stop()
        self.player.stop()
        super().hideEvent(event)

    def _shuffle_step(self):
        if not self._active:
            self.shuffle_timer.stop()
            return
        if self._shuffle_index < 18:
            item = self.SHUFFLE_FRAMES[self._shuffle_index % len(self.SHUFFLE_FRAMES)]
            self.status.setText(f"Shuffling…  {item}")
            self._shuffle_index += 1
            return
        self.shuffle_timer.stop()
        self._reveal_selected_reward()

    def _reveal_selected_reward(self):
        selected = self._selected
        filename = self.VIDEO_FILES.get(selected)
        video_path = self._video_dir / filename if filename else None
        if video_path and video_path.is_file():
            self.status.setText(f"Sector 7 selected: {selected}")
            self.video_widget.show()
            self.player.setSource(QUrl.fromLocalFile(str(video_path.resolve())))
            self.player.play()
            # Allow the student to proceed even if a long clip is still playing.
            self.continue_button.setEnabled(True)
        else:
            self.video_widget.hide()
            if selected == "Glue":
                self.status.setText("Sector 7 selected: Glue\nNo Glue MP4 was supplied. The reward result is still valid.")
            else:
                self.status.setText(f"Sector 7 selected: {selected}\nAnimation file is missing; showing the text result instead.")
            self.continue_button.setEnabled(True)

    def _video_error(self, error, message):
        if not self._active:
            return
        self.video_widget.hide()
        self.status.setText(f"Sector 7 selected: {getattr(self, '_selected', 'reward')}\nVideo playback unavailable: {message or 'unsupported video format'}")
        self.continue_button.setEnabled(True)

    def _media_status_changed(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.player.stop()

    def _go_back(self):
        self.shuffle_timer.stop()
        self.player.stop()
        previous_source = self.controller.redemption_source
        if self.controller.cancel_pending_reward():
            self.nav.go("points" if previous_source == "verified_points" else "deposit")
