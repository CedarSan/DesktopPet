# DesktopPet
A Python-based framework for Windows desktop pets, designed to help you quickly create your own desktop pet.

# Model Choose
There are two models to choose from here. First is ‘Live2dLoader’, followed by 'AlbumLoader'. Of course, I assume you already know what Live2D means, But what does "AlbumLoader" mean?

Simply put, it is a collection of images that are cycled through—using different state machines and display intervals—to create an animation-like effect.

You can see file "Models/CatAlbum", This is a simple example of mine.

# How to make a model
Naturally, creating Live2D content requires specialized software; I won’t go into too much detail about that here. However, we could create a collection of image albums; that would be relatively simple.

First, we need an entry file, which is `index.json`.

```json
# In fact, JSON does not allow comments.(A rant from CedarSan)
{
    # Section_1 Collection of standby images, along with pause types and durations
    "ActionImage": ["Cat.png"], # Your image collection consists of multiple images; you only need to provide their relative paths.
    "PauseTime": {
        "PauseType": "common", # There are two types of pauses: "common" and "alone". It means shared and separate.
        "Time": 60 # Just a times.
    },
    # Section_2 Assigning actions to a desktop pet
    "Motions": {
        "Drink": {
            "File": "Actions/Drink.json",
            "FadeInTime": 0.5,
            "FadeOutTime": 0.5
        }
    }
}
```

Alright, let’s take a look at the action files.

```json
{
    # They look quite similar, don't they?
    "ActionImage": [
        "Images/drink_0.png",
        "Images/drink_1.png",
        "Images/drink_2.png",
        "Images/drink_3.png"],
    "PauseTime": {
        "PauseType": "alone",
        "Time": [0.2, 0.6, 0.2, 0.2] # Note that the count here must match the number of images above; otherwise, it will likely trigger an error—though I haven't actually tested this myself.
    }
}
```

Finally, insert your images; you are free to arrange the structure however you like—just make sure to include the necessary labels.

You have now completed a simple, loadable model.

# How to use

```python
# First, you need to call these two key files.
from DesktopPetShell import DesktopPetShell, SystemTray
from ModelLoader import Live2dLoader, AlbumLoader
# as well as some libraries you will need
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QMouseEvent, QSurfaceFormat
from PySide6.QtWidgets import QApplication
# Of course, you can also use the function I’ve provided for obtaining the path.
from basic.run_route import route_by_use_file


# Create your own desktop pet by inheriting from the base framework.
class MyCustomPet(DesktopPetShell):
    def __init__(self, model, tray):
        super().__init__(model, tray)
        self.dragging = False
        self.drag_offset = QPoint()
    # You can use PySide6 to take full control over editing your desktop pet.
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton and self.is_hovered:
            self.dragging = True
            self.drag_offset = event.globalPosition().toPoint() - self.pos()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton and self.is_hovered:
            self.model.play_action("Drink") 
    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
            event.accept()
    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.MouseButton.LeftButton and self.dragging:
            self.move(event.globalPosition().toPoint() - self.drag_offset)
            event.accept()


# Next, launch the program.
if __name__ == "__main__":
    # OpenGL Global Configuration
    fmt = QSurfaceFormat()
    fmt.setAlphaBufferSize(8)
    fmt.setSamples(4)
    QSurfaceFormat.setDefaultFormat(fmt)


    # Create a tray icon so that you can find it in your system tray.
    tray = SystemTray(title="MyDesktopPet").add_active_quit()


    # Select your models and load them
    model = AlbumLoader(route_by_use_file("Models", "CatAlbum", "index.json"))
    # model = Live2dLoader(...)


    # start up!
    shell = MyCustomPet(model, tray)
    shell.show()
    sys.exit(app.exec())
```

Of course, don't forget to install the prerequisites.

```bash
pip install PySide6
pip install PyOpenGL live2d-py
```

# Visual Effects
Once it’s running, you’ll see a giant catgirl on your screen; it might look a bit blurry, but that’s normal.

When you right-click her, she will perform a tea-drinking action.

As for why his background turns white rather than transparent during the action... ~~Actually, I was just too lazy to cut out the image.~~


# What have I done?

First, I created a base class to synchronize the function calls for "Live2dLoader" and "AlbumLoader".

You can use the `play_action` function to play the model's actions.

You can use the function `get_actions` to retrieve the actions that can be played.

Next, I created a universal enclosure.

This generic shell contains only a single sprite collision area, which can be used to detect whether the mouse is hovering over the desktop pet. You can access `is_hovered` to retrieve it.


# Future Updates
Optimization, optimization, optimization—yes, endless optimization.

Next, I’ll try integrating the OpenAI library so you can interact with your desktop pet.


# Acknowledgments
Thank you to DeepSeek for your ongoing companionship and technical support.

Thank you to all the players who have read this article and used my framework.
