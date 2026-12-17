from http.client import HTTPException
from fastapi import FastAPI, File, UploadFile, Form, Request
import datetime, os, shutil, connection, analysis
from exif import Image
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()

pictures_dir = os.path.expanduser("~/Pictures")
app.mount("/pics", StaticFiles(directory=pictures_dir), name="pictures")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.post('/save_image/')
async def recieve_upload_file(
    image: UploadFile = File(...),
    cameraID: int = Form(...),
    plotID: int = Form(...),
    ):
    
    image.file.seek(0)
    meta_image = Image(image.file)
    img_datetime = datetime.datetime.strptime(meta_image.datetime_original, '%Y:%m:%d %H:%M:%S')

    target_dir = f"~/Pictures/plot_{cameraID}"
    full_dir = os.path.expanduser(target_dir)
    os.makedirs(full_dir, exist_ok=True)
    file_path = os.path.join(full_dir, image.filename)

    image.file.seek(0)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(image.file, buffer)

    try:
        connection.insertPictureData(plotID, cameraID, img_datetime, file_path, image.filename)
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail="Failed to record image in database")
    
    return {
        "status": "success",
        "cameraID": cameraID,
        "plotID": plotID,
        "filename": image.filename,
        "datetime": img_datetime,
        "saved_path": file_path
    }

@app.get("/")
def directory(request: Request):

    camera_ids = connection.countCameras()
    footer_count = connection.footerDisplay()

    context = {
        "request": request, 
        "camera_ids": camera_ids,
        "footer_count": footer_count
    }
    
    return templates.TemplateResponse(request=request, name="index.html", context=context)

@app.get("/folder")
def folder(request: Request, id: int = None):

    image_list = connection.folderList(id)

    context = {
        "request": request,
        "image_list": image_list
    }

    return templates.TemplateResponse(request=request, name="folder.html", context=context)

@app.get("/image-path")
def imagePath(request: Request, id: int = None):

    imagePath = connection.dbImagePath(id)

    return FileResponse(imagePath)

@app.get("/search")
def searchPage(request: Request):

    camera_ids = connection.countCameras()
    test_types = ["green cover", "excess green", "dgci"]
    row_count = None
    params = request.query_params

    selected_plots = request.query_params.getlist("plots") or None
    selected_tests = request.query_params.getlist("test_types") or None
    s_date = (
        datetime.date.fromisoformat(params["s_date"])
        if params.get("s_date")
        else None
    )
    e_date = (
        datetime.date.fromisoformat(params["e_date"])
        if params.get("e_date")
        else None
    )
    
    context = {
            "request": request, 
            "camera_ids": camera_ids,
            "test_types": test_types,
            "row_count": row_count
    }

    if selected_plots and selected_tests and s_date and e_date:
        c_date = s_date <= e_date
        if c_date:
            selected_rows = connection.specificSearch(selected_plots, selected_tests, s_date, e_date)
            context["selected_rows"] = selected_rows
            context["row_count"] = len(selected_rows)

            return templates.TemplateResponse(request=request, name="search.html", context=context)

    return templates.TemplateResponse(request=request, name="search.html", context=context)

if __name__ == "__main__":
    import uvicorn

    connection.initTables()
    connection.initRows()

    ort_session = analysis.load_model("turf_model.onnx")

    uvicorn.run("main:app", host="100.76.229.28", port=8000, reload=True)