<?php
// Chemin exact (Windows avec espaces)
$baseDir = "C:\\Users\\6712330L\\OneDrive - SNCF\\PAR\\projet";

// Vérification que le dossier existe
if (!is_dir($baseDir)) {
    die("Erreur : le dossier n'existe pas → " . htmlspecialchars($baseDir));
}

// Parcours récursif
$directoryIterator = new RecursiveDirectoryIterator($baseDir, FilesystemIterator::SKIP_DOTS);
$iterator = new RecursiveIteratorIterator($directoryIterator);

$filesByProject = [];

foreach ($iterator as $file) {
    if ($file->isDir()) {
        continue;
    }

    // Filtre sur .html
    if (strtolower($file->getExtension()) !== 'html') {
        continue;
    }

    // Chemin relatif
    $relativePath = str_replace($baseDir . DIRECTORY_SEPARATOR, '', $file->getPathname());
    $parts = explode(DIRECTORY_SEPARATOR, $relativePath);
    $project = $parts[0];

    if ($project === basename($relativePath)) {
        continue;
    }

    $filesByProject[$project][] = $relativePath;
}

ksort($filesByProject);
foreach ($filesByProject as $project => &$files) {
    sort($files, SORT_NATURAL | SORT_FLAG_CASE);
}
unset($filesByProject, $files);
?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <title>Menu des projets HTML</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        h2 { border-bottom: 2px solid #006272; margin-top: 25px; }
        ul { list-style: none; padding-left: 0; }
        li { margin: 6px 0; }
        a { color: #006272; text-decoration: none; }
        a:hover { text-decoration: underline; }
        small { color: #999; margin-left: 10px; }
    </style>
</head>
<body>
<h1>Projets HTML</h1>

<?php foreach ($filesByProject as $project => $files): ?>
    <h2><?php echo htmlspecialchars($project, ENT_QUOTES, 'UTF-8'); ?></h2>
    <ul>
        <?php foreach ($files as $relativePath): ?>
            <li>
                <a href="<?php echo htmlspecialchars($relativePath, ENT_QUOTES, 'UTF-8'); ?>">
                    <?php echo htmlspecialchars(basename($relativePath), ENT_QUOTES, 'UTF-8'); ?>
                </a>
                <small><?php echo htmlspecialchars($relativePath, ENT_QUOTES, 'UTF-8'); ?></small>
            </li>
        <?php endforeach; ?>
    </ul>
<?php endforeach; ?>

</body>
</html>