/* Native macOS-only test-fixture generator and PDF renderer. */
#include <ApplicationServices/ApplicationServices.h>
#include <CoreText/CoreText.h>
#include <ImageIO/ImageIO.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static CFURLRef url(const char *path) {
    return CFURLCreateFromFileSystemRepresentation(NULL, (const UInt8 *)path, strlen(path), false);
}
static void text(CGContextRef c, double x, double y, double size, const char *s) {
    CFStringRef str = CFStringCreateWithCString(NULL, s, kCFStringEncodingUTF8);
    CTFontRef font = CTFontCreateWithName(CFSTR("Helvetica"), size, NULL);
    const void *keys[] = {kCTFontAttributeName, kCTForegroundColorFromContextAttributeName};
    const void *vals[] = {font, kCFBooleanTrue};
    CFDictionaryRef attrs = CFDictionaryCreate(NULL, keys, vals, 2, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFAttributedStringRef attr = CFAttributedStringCreate(NULL, str, attrs);
    CTLineRef line = CTLineCreateWithAttributedString(attr);
    CGContextSetTextMatrix(c, CGAffineTransformIdentity);
    CGContextSetTextPosition(c, x, y);
    CGContextSetGrayFillColor(c, 0, 1);
    CTLineDraw(line, c);
    CFRelease(line); CFRelease(attr); CFRelease(attrs); CFRelease(font); CFRelease(str);
}
static void page(CGContextRef c, int number, int total) {
    char buf[128];
    text(c, 42, 787, 22, "HP LaserJet P1102");
    text(c, 42, 764, 12, "Проверка печати: текст, линии и полутона");
    snprintf(buf, sizeof(buf), "A4  |  Страница %d из %d  |  Apple Silicon", number, total);
    text(c, 42, 742, 9, buf);
    text(c, 42, 706, 11, "Русский текст: Съешь ещё этих мягких французских булок.");
    text(c, 42, 686, 10, "Latin: The quick brown fox jumps over the lazy dog. 0123456789");
    for (int i = 0; i < 4; i++) {
        double sizes[] = {5, 7, 9, 12};
        snprintf(buf, sizeof(buf), "%.0f pt: ABCDE abcde 012345 - Проверка мелкого текста", sizes[i]);
        text(c, 42, 655 - i * 19, sizes[i], buf);
    }
    text(c, 42, 553, 11, "Толщина линий");
    double widths[] = {0.1, 0.25, 0.5, 1, 2, 4};
    CGContextSetGrayStrokeColor(c, 0, 1);
    for (int i = 0; i < 6; i++) {
        double y = 533 - i * 17;
        snprintf(buf, sizeof(buf), "%.2g pt", widths[i]);
        text(c, 42, y - 2, 8, buf);
        CGContextSetLineWidth(c, widths[i]);
        CGContextMoveToPoint(c, 100, y); CGContextAddLineToPoint(c, 550, y); CGContextStrokePath(c);
    }
    text(c, 42, 414, 11, "Полутона: от белого к чёрному");
    for (int i = 0; i < 11; i++) {
        double x = 42 + i * 46;
        CGContextSetGrayFillColor(c, 1 - i / 10.0, 1);
        CGContextFillRect(c, CGRectMake(x, 355, 44, 44));
        snprintf(buf, sizeof(buf), "%d%%", i * 10);
        text(c, x + 7, 341, 7, buf);
    }
    CGColorSpaceRef gray = CGColorSpaceCreateDeviceGray();
    CGFloat components[] = {1, 1, 0, 1}, locations[] = {0, 1};
    CGGradientRef gradient = CGGradientCreateWithColorComponents(gray, components, locations, 2);
    CGContextSaveGState(c);
    CGContextClipToRect(c, CGRectMake(42, 294, 510, 27));
    CGContextDrawLinearGradient(c, gradient, CGPointMake(42, 294), CGPointMake(552, 294), 0);
    CGContextRestoreGState(c);
    CGGradientRelease(gradient); CGColorSpaceRelease(gray);
    text(c, 42, 266, 10, "Проверьте плавный переход и различимость соседних полутонов.");
    CGContextSetGrayStrokeColor(c, 0, 1); CGContextSetLineWidth(c, 0.35);
    for (int i = 0; i < 80; i++) {
        CGContextMoveToPoint(c, 42 + i * 2.4, 166);
        CGContextAddLineToPoint(c, 42 + i * 2.4, 238);
    }
    for (int i = 0; i < 30; i++) {
        CGContextMoveToPoint(c, 310, 166 + i * 2.4);
        CGContextAddLineToPoint(c, 551, 166 + i * 2.4);
    }
    CGContextStrokePath(c);
    text(c, 42, 139, 10, "Линии должны быть ровными; буквы - чёткими и без пропусков.");
    text(c, 42, 119, 10, "Для первого теста выберите одностороннюю печать и одну копию.");
    text(c, 42, 64, 8, "Тестовая страница для HP P1102 по USB. Бумага: A4.");
}
int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "Usage: testpage output.pdf output.png [pages]\n"); return 1; }
    int pages = argc > 3 ? atoi(argv[3]) : 1;
    if (pages < 1 || pages > 10) return 1;
    CGRect media = CGRectMake(0, 0, 595.276, 841.89);
    CFURLRef pdfURL = url(argv[1]);
    CGContextRef pdf = CGPDFContextCreateWithURL(pdfURL, &media, NULL);
    if (!pdf) return 1;
    for (int i = 1; i <= pages; i++) {
        CGContextBeginPage(pdf, &media); page(pdf, i, pages); CGContextEndPage(pdf);
    }
    CGPDFContextClose(pdf); CGContextRelease(pdf);
    CGPDFDocumentRef doc = CGPDFDocumentCreateWithURL(pdfURL);
    CFRelease(pdfURL);
    if (!doc) return 1;
    size_t width = 893, height = 1263;
    CGColorSpaceRef color = CGColorSpaceCreateDeviceRGB();
    CGContextRef bitmap = CGBitmapContextCreate(NULL, width, height, 8, width * 4, color, kCGImageAlphaPremultipliedLast);
    CGColorSpaceRelease(color);
    if (!bitmap) return 1;
    CGContextSetGrayFillColor(bitmap, 1, 1); CGContextFillRect(bitmap, CGRectMake(0, 0, width, height));
    CGPDFPageRef first = CGPDFDocumentGetPage(doc, 1);
    CGContextScaleCTM(bitmap, width / media.size.width, height / media.size.height);
    CGContextDrawPDFPage(bitmap, first);
    CGImageRef image = CGBitmapContextCreateImage(bitmap);
    CFURLRef pngURL = url(argv[2]);
    CGImageDestinationRef dest = CGImageDestinationCreateWithURL(pngURL, CFSTR("public.png"), 1, NULL);
    if (!dest) return 1;
    CGImageDestinationAddImage(dest, image, NULL);
    int ok = CGImageDestinationFinalize(dest);
    CFRelease(dest); CFRelease(pngURL); CGImageRelease(image); CGContextRelease(bitmap); CGPDFDocumentRelease(doc);
    return ok ? 0 : 1;
}
