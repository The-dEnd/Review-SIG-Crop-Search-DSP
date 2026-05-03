import sys
import os
import math
from PyQt5.QtWidgets import QApplication, QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import QGraphicsEllipseItem
from PyQt5.QtGui import QBrush, QColor


class MapView(QGraphicsView):
    TILE_SIZE = 256

    def __init__(self, tile_folder):
        super().__init__()
        self.tile_folder = tile_folder
        self.zoom = 6
        self.scene = QGraphicsScene()
        self.setScene(self.scene)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self._markers = []  # list of (lat, lon) tuples, persists across zoom changes
        self.load_tiles()

    def load_tiles(self): #load the tiles of appropriate zooom level to create a "big picture"
        self.scene.clear()
        z_path = os.path.join(self.tile_folder, "z" + str(self.zoom) + "\\0")
        if not os.path.exists(z_path):
            return
        for x in os.listdir(z_path):
            x_path = os.path.join(z_path, x) + "\\0"
            for y_file in os.listdir(x_path):
                if not y_file.endswith(".png"):
                    continue
                y = y_file.replace(".png", "")
                tile_path = os.path.join(x_path, y_file)
                pix = QPixmap(tile_path)
                item = QGraphicsPixmapItem(pix)
                xi = int(x.replace("x", ""))
                yi = int(y.replace("y", ""))
                item.setPos(xi * self.TILE_SIZE, yi * self.TILE_SIZE)
                self.scene.addItem(item)
        self.scene.setSceneRect(self.scene.itemsBoundingRect())
        self._draw_all_markers()

    def _tiles_exist(self, zoom): #checks if zoom level exists in tiles
        z_path = os.path.join(self.tile_folder, "z" + str(zoom) + "\\0")
        return os.path.exists(z_path)

    def _draw_all_markers(self): #at current zoom level, add markers stored in the list
        for lat, lon in self._markers:
            px, py = self._latlon_to_scene(lat, lon)
            marker = QGraphicsEllipseItem(-5, -5, 10, 10)
            marker.setBrush(QBrush(QColor("red")))
            marker.setZValue(1)
            marker.setPos(px, py)
            self.scene.addItem(marker)

    def add_marker(self, latlon): #add a marker to the list
        lat,lon = latlon
        self._markers.append((lat, lon))
        px, py = self._latlon_to_scene(lat, lon)
        marker = QGraphicsEllipseItem(-5, -5, 10, 10)
        marker.setBrush(QBrush(QColor("red")))
        marker.setZValue(1)
        marker.setPos(px, py)
        self.scene.addItem(marker)
        
    def clear_markers(self): #removes markers and reload the map
        self._markers = []
        self.load_tiles()  # load_tiles already calls scene.clear() then _draw_all_markers()

    def _latlon_to_scene(self, lat, lon):
        """Convert lat/lon to scene coordinates (scene uses absolute tile pixel coords)."""
        px, py = self.latlon_to_pixels(lat, lon, self.zoom)
        return px, py


    def recenter_map(self):
        """Select the best zoom level and center the view to fit all markers."""
        if not self._markers:
            return

        #get rectangle of all coordinates
        lats = [lat for lat, lon in self._markers]
        lons = [lon for lat, lon in self._markers]
        min_lat, max_lat = min(lats), max(lats)
        min_lon, max_lon = min(lons), max(lons)
        center_lat = (min_lat + max_lat) / 2
        center_lon = (min_lon + max_lon) / 2

        vw = self.viewport().width()
        vh = self.viewport().height()


        best_zoom = 5  # fallback to minimum
        for zoom in range(9, 4, -1):  # try from closest to farthest zoom
            if not self._tiles_exist(zoom):
                continue
            px_min, py_min = self.latlon_to_pixels(min_lat, min_lon, zoom)
            px_max, py_max = self.latlon_to_pixels(max_lat, max_lon, zoom)
            span_x = abs(px_max - px_min)
            span_y = abs(py_max - py_min)


        self.zoom = best_zoom-1 #unzoom a bit, to have a better view
        self.load_tiles()

        # Center on the midpoint of all markers
        cx, cy = self.latlon_to_pixels(center_lat, center_lon, self.zoom)
        self.centerOn(cx, cy)

    def wheelEvent(self, event): #handles mouse wheel for zoom in/out
        anchor_scene = self.mapToScene(event.pos())

        new_zoom = self.zoom + (1 if event.angleDelta().y() > 0 else -1)
        new_zoom = max(5, min(new_zoom, 9))

        # If no tiles exist for the requested zoom, do nothing
        if not self._tiles_exist(new_zoom):
            return

        previous_zoom = self.zoom
        self.zoom = new_zoom
        self.load_tiles()

        #find the mouse current coordinates
        anchor_lat, anchor_lon = self.pixels_to_latlon(
            anchor_scene.x(), anchor_scene.y(), previous_zoom
        )
        new_scene_x, new_scene_y = self.latlon_to_pixels(anchor_lat, anchor_lon, self.zoom)

        viewport_pos = event.pos()
        self.centerOn(new_scene_x, new_scene_y)
        delta_x = viewport_pos.x() - self.viewport().width() / 2
        delta_y = viewport_pos.y() - self.viewport().height() / 2
        self.horizontalScrollBar().setValue(
            int(self.horizontalScrollBar().value() - delta_x)
        )
        self.verticalScrollBar().setValue(
            int(self.verticalScrollBar().value() - delta_y)
        )

    def latlon_to_tile(self, lat, lon, zoom): #find the tile matching coordinates
        lat_rad = math.radians(lat)
        n = 2 ** (zoom - 1)  # tile folders use zoom-1 scale
        xtile = int((lon + 180.0) / 360.0 * n)
        ytile = int(
            (1.0 - math.log(math.tan(lat_rad) + 1 / math.cos(lat_rad)) / math.pi)
            / 2.0 * n
        )
        return xtile, ytile

    def latlon_to_pixels(self, lat, lon, zoom): #find pixels matching coordinates on a tile
        lat_rad = math.radians(lat)
        n = 2 ** (zoom - 1)  # tile folders use zoom-1 scale
        x = (lon + 180.0) / 360.0 * n
        y = (1.0 - math.log(math.tan(lat_rad) + 1 / math.cos(lat_rad)) / math.pi) / 2.0 * n
        px = x * 256
        py = y * 256
        return px, py

    def pixels_to_latlon(self, px, py, zoom):#Inverse of latlon_to_pixels — used to recover geography from a scene point.
        n = 2 ** (zoom - 1)  # tile folders use zoom-1 scale
        x = px / 256.0
        y = py / 256.0
        lon = x / n * 360.0 - 180.0
        lat_rad = math.atan(math.sinh(math.pi * (1 - 2 * y / n)))
        lat = math.degrees(lat_rad)
        return lat, lon