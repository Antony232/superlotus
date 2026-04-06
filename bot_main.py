from app.application import SuperLotusApplication


app = SuperLotusApplication()
app.bootstrap()


if __name__ == "__main__":
    app.run()
