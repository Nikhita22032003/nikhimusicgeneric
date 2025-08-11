import express, { Request, Response } from 'express';
import multer from 'multer';
import path from 'path';

// Setup storage engine and destination folder for uploaded files
const storage = multer.diskStorage({
  destination: (req, file, cb) => {
    cb(null, 'uploads/'); // make sure this folder exists
  },
  filename: (req, file, cb) => {
    // Save file with original name + timestamp
    const ext = path.extname(file.originalname);
    const baseName = path.basename(file.originalname, ext);
    cb(null, `${baseName}-${Date.now()}${ext}`);
  }
});

// File filter to accept only mp3 and wav files
const fileFilter = (req: Request, file: Express.Multer.File, cb: multer.FileFilterCallback) => {
  const allowedTypes = ['audio/mpeg', 'audio/wav', 'audio/wave', 'audio/x-wav'];
  if (allowedTypes.includes(file.mimetype)) {
    cb(null, true);
  } else {
    cb(new Error('Only mp3 and wav audio files are allowed'));
  }
};

const upload = multer({ storage, fileFilter });

const app = express();
const PORT = 3000;

// Serve the uploads folder statically so you can access uploaded files if needed
app.use('/uploads', express.static(path.join(__dirname, 'uploads')));

// Single file upload endpoint
app.post('/upload', upload.single('audio'), (req: Request, res: Response) => {
  if (!req.file) {
    return res.status(400).json({ error: 'No file uploaded or invalid file type' });
  }
  // Respond with uploaded file info
  res.json({
    message: 'File uploaded successfully',
    filename: req.file.filename,
    path: `/uploads/${req.file.filename}`
  });
});

// Basic test route
app.get('/', (req: Request, res: Response) => {
  res.send('Audio upload server is running!');
});

app.listen(PORT, () => {
  console.log(`Server started at http://localhost:${PORT}`);
});
